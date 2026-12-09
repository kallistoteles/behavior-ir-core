use super::*;
use behavior_engine::store::documents::StoreError;
use behavior_store::commands::CommandStreamRequest;

fn expect_code(error: StoreError, expected: &'static str) -> BenchResult<()> {
    match error {
        StoreError::Contract { code, .. } if code == expected => Ok(()),
        error => Err(format!("expected {expected}, observed {error:?}").into()),
    }
}

fn tick() -> String {
    json!({"format":"behavior.invocation.v1","capability":"tick","bindings":{},"input":{},"context":{}})
        .to_string()
}

fn program_maps(old: &Module, new: &Module) -> BTreeMap<String, Module> {
    BTreeMap::from([
        (old.behavior_version(), old.clone()),
        (new.behavior_version(), new.clone()),
    ])
}

pub(super) fn changed_program(root: &Path) -> BenchResult<()> {
    mkdir(root)?;
    let journal = root.join("journal");
    let responses = root.join("responses");
    mkdir(&journal)?;
    mkdir(&responses)?;
    let old = ld8::module(false, false)?;
    let new = ld8::module(true, false)?;
    assert_ne!(old.behavior_version(), new.behavior_version());
    let analysis = observation::analysis(&new)?;
    let seed = (0..128)
        .flat_map(|i| {
            let p = format!("p{i:04}");
            let c = format!("c{i:04}");
            [
                SeedEntity {
                    entity: "Parent".into(),
                    value: json!({"id": p, "phase": "Open"}),
                },
                SeedEntity {
                    entity: "Child".into(),
                    value: json!({"id": c, "owner": p, "phase": "Active"}),
                },
            ]
        })
        .collect();
    let policy = EvidencePolicyV2::from_json(
        r#"{"execution_policies":[],"format":"behavior.evidence_policy.v2","require":"none","trusted_authorities":[]}"#,
    )?;
    let genesis = genesis_v2_for(&old, policy, seed)?;
    let mut reference = Store::create(Capture::new(InMemoryBackend::new()), &old, genesis.clone())?;
    let mut stale_store = Store::create(
        Capture::with_handoff(JournalBackend::open(&journal)?, true),
        &old,
        genesis,
    )?;
    let origin = reference.history_at(0)?;
    assert_eq!(origin, stale_store.history_at(0)?);
    let finish = request("finish");
    let activate = request("activate");
    for i in 0..8 {
        let input = if i % 2 == 0 { &finish } else { &activate };
        let (want, _, want_head) = original(&mut reference, &old, input)?;
        let (got, _, got_head) = original(&mut stale_store, &old, input)?;
        assert_eq!((want, want_head), (got, got_head));
    }
    let parent = reference.current_history()?;
    assert_eq!(parent, stale_store.current_history()?);
    let mut writer_store =
        Store::open(Capture::with_handoff(JournalBackend::open(&journal)?, true))?;
    let write_capture = writer_store.backend().last.clone();
    let observer = Store::open(JournalBackend::open(&journal)?)?;
    let modules = program_maps(&old, &new);
    let missing_old = BTreeMap::from([(new.behavior_version(), new.clone())]);
    let migrations = BTreeMap::new();

    let mut stale = Session::open(
        &mut stale_store,
        &old,
        establish(&origin, &parent, &old, &modules, &migrations),
    )?;
    let t = Instant::now();
    stale.prepare(&decode(&finish)?, NOW, None)?;
    let stale_prepare_ns = ns(t);
    assert_eq!(stale.status(), SessionStatus::Prepared);
    let t = Instant::now();
    let setup = Session::open(
        &mut writer_store,
        &new,
        establish(&origin, &parent, &old, &missing_old, &migrations),
    );
    let error = match setup {
        Ok(_) => return Err("missing old program established a prefix".into()),
        Err(error) => error,
    };
    expect_code(error, "SESSION_PREFIX_INVALID")?;
    let missing_archive_refusal_ns = ns(t);
    let t = Instant::now();
    let mut writer = Session::open(
        &mut writer_store,
        &new,
        establish(&origin, &parent, &old, &modules, &migrations),
    )?;
    let establishment_ns = ns(t);

    let tick = tick();
    let mut samples = Vec::new();
    let mut previous = parent.clone();
    let mut last_hash = String::new();
    let mut stale_error_ns = 0;
    for (index, id) in ["same-tick-1", "same-tick-2"].into_iter().enumerate() {
        let (want, bundle, head) = original(&mut reference, &new, &tick)?;
        assert_eq!(head.state, parent.state);
        assert_eq!(head.position, previous.position + 1);
        assert_ne!(head.record, previous.record);
        let reference_call = serde_json::to_value(
            reference
                .backend()
                .last
                .borrow()
                .as_ref()
                .ok_or("reference physical product")?,
        )?;
        let expected = observation::complete(
            &reference,
            &new,
            &analysis,
            serde_json::from_str(&want)?,
            serde_json::to_value(&bundle)?,
            reference_call,
            &previous,
            &head,
        )?;
        let t = Instant::now();
        writer.prepare(&decode(&tick)?, NOW, None)?;
        let prepare_ns = ns(t);
        let t = Instant::now();
        assert_eq!(writer.commit_with_recovery(id)?.history, head);
        let commit_ns = ns(t);
        let reply = responses.join(format!("{id}.json"));
        let t = Instant::now();
        {
            let mut sink = Sink::open(&reply)?;
            assert_eq!(writer.deliver(&mut sink)?.history, head);
            assert_eq!(sink.syncs, 1);
        }
        let delivery_ns = ns(t);

        if index == 0 {
            let t = Instant::now();
            let error = stale
                .commit_with_recovery("old-program-pending")
                .expect_err("old same-state parent advanced");
            expect_code(error, "SESSION_HISTORY_MOVED")?;
            stale_error_ns = ns(t);
            assert_eq!(stale.status(), SessionStatus::Quarantined);
            assert_eq!(stale.history(), &parent);
        }
        let reply = read(&reply)?;
        assert_eq!(reply, want.as_bytes());
        let support: Value =
            serde_json::from_slice(&read(&journal.join(format!("operation-{id}.json")))?)?;
        assert_eq!(support["observation"], want);
        let call = serde_json::to_value(
            write_capture
                .borrow()
                .as_ref()
                .ok_or("actual physical product")?,
        )?;
        let actual = observation::complete(
            &observer,
            &new,
            &analysis,
            serde_json::from_slice(&reply)?,
            support["bundle"].clone(),
            call,
            &previous,
            &head,
        )?;
        let all_eight = serde_json::to_vec(&actual)?;
        assert_eq!(all_eight, serde_json::to_vec(&expected)?);
        assert!(observer.backend().record(head.position + 1)?.is_none());
        last_hash = digest(&reply);
        samples.push(json!({"prepare_ns":prepare_ns,"commit_ns":commit_ns,"delivery_ns":delivery_ns,
                            "history":head.as_json(),"observations_sha256":digest(&all_eight),"reply_sha256":last_hash}));
        previous = head;
    }
    drop(writer);
    drop(stale);
    assert_eq!(writer_store.current_history()?, previous);
    assert_eq!(stale_store.current_history()?, previous);
    let stream = CommandStreamRequest::from_json(&json!({
        "format":"behavior.command_stream_request.v1","after":parent.as_json(),"through":previous.as_json(),
        "max_records":2
    }).to_string())?;
    let read = Instant::now();
    let actual = observer.commands_since(&stream)?;
    let command_read_ns = ns(read);
    let expected = reference.commands_since(&stream)?;
    assert_eq!(actual.as_json(), expected.as_json());
    assert_eq!(actual.items().len(), 4);
    let mut ids = std::collections::BTreeSet::new();
    for position in [9, 10] {
        let occurrences = actual
            .items()
            .iter()
            .filter(|x| x.history_position() == position)
            .collect::<Vec<_>>();
        assert_eq!(occurrences.len(), 2);
        assert_eq!(occurrences[0].intent(), occurrences[1].intent());
        assert_ne!(
            occurrences[0].multiplicity_index(),
            occurrences[1].multiplicity_index()
        );
        assert_eq!(
            occurrences[0].commit_record_hash(),
            occurrences[1].commit_record_hash()
        );
        for command in occurrences {
            assert!(ids.insert(command.command_occurrence_id()));
        }
    }

    write_json(
        &root.join("same-state-contract.json"),
        &json!({
            "origin":origin.as_json(),"head":previous.as_json(),"operation_id":"same-tick-2",
            "old_behavior":old.behavior_version(),"new_behavior":new.behavior_version(),"reply_sha256":last_hash,
        }),
    )?;
    let result = json!({
        "format":"core038.endpoint153-same-state-prefix.v1",
        "population":256,"initial_history":8,"state_preserved":true,"history_steps_added":2,
        "missing_archive_refusal_ns":missing_archive_refusal_ns,"missing_archive_code":"SESSION_PREFIX_INVALID",
        "new_program_establishment_ns":establishment_ns,"stale_prepare_ns":stale_prepare_ns,
        "stale_rejection_ns":stale_error_ns,"stale_code":"SESSION_HISTORY_MOVED",
        "command_read_ns":command_read_ns,"distinct_occurrences":ids.len(),"duplicate_intents_per_event":2,
        "command_stream_sha256":digest(&serde_json::to_vec(&actual.as_json())?),
        "transition_samples":samples,
        "matched_original_observations_per_transition":8,"whole_product_complete":false
    });
    write_json(&root.join("changed-program.json"), &result)?;
    println!("{}", result);
    Ok(())
}

pub(super) fn restart_changed_program(root: &Path) -> BenchResult<()> {
    let contract: Value = serde_json::from_slice(&read(&root.join("same-state-contract.json"))?)?;
    let origin: HistoryRef = serde_json::from_value(contract["origin"].clone())?;
    let head: HistoryRef = serde_json::from_value(contract["head"].clone())?;
    let old = ld8::module(false, false)?;
    let new = ld8::module(true, false)?;
    assert_eq!(old.behavior_version(), contract["old_behavior"]);
    assert_eq!(new.behavior_version(), contract["new_behavior"]);
    let modules = program_maps(&old, &new);
    let migrations = BTreeMap::new();
    let open = Instant::now();
    let mut store = Store::open(JournalBackend::open(&root.join("journal"))?)?;
    let id = contract["operation_id"].as_str().ok_or("id")?;
    let reply = root.join("responses/restarted.json");
    {
        let mut accepted = Session::recover(
            &mut store,
            &new,
            establish(&origin, &head, &old, &modules, &migrations),
            id,
        )?;
        let mut sink = Sink::open(&reply)?;
        assert_eq!(accepted.deliver(&mut sink)?.history, head);
        assert_eq!(sink.syncs, 1);
    }
    let restart_ns = ns(open);
    assert_eq!(digest(&read(&reply)?), contract["reply_sha256"]);
    assert_eq!(
        read(&reply)?,
        read(&root.join("responses").join(format!("{id}.json")))?
    );
    let refused = Session::recover(
        &mut store,
        &new,
        establish(&origin, &head, &old, &modules, &migrations),
        "old-program-pending",
    );
    let error = match refused {
        Ok(_) => return Err("same-state stale operation recovered as accepted".into()),
        Err(error) => error,
    };
    expect_code(error, "SESSION_OPERATION_CONFLICT")?;
    assert_eq!(store.current_history()?, head);
    assert!(store.backend().record(head.position + 1)?.is_none());
    let result = json!({
        "format":"core038.endpoint153-same-state-restart.v1", "restart_and_reply_ns":restart_ns,
        "head":head.as_json(),"exact_original_response":true,"no_append":true,
        "stale_recovery_code":"SESSION_OPERATION_CONFLICT","whole_product_complete":false
    });
    write_json(&root.join("changed-program-restart.json"), &result)?;
    println!("{}", result);
    Ok(())
}
