use super::*;
use behavior_engine::store::documents::StoreError;

fn refusal(error: StoreError, expected: &'static str) -> BenchResult<()> {
    match error {
        StoreError::Contract { code, .. } if code == expected => Ok(()),
        error => Err(format!("expected {expected}, observed {error:?}").into()),
    }
}

struct SyncAsFlush {
    target: File,
    bytes: usize,
}

impl Write for SyncAsFlush {
    fn write(&mut self, data: &[u8]) -> io::Result<usize> {
        let written = self.target.write(data)?;
        self.bytes += written;
        Ok(written)
    }

    fn flush(&mut self) -> io::Result<()> {
        self.target.sync_all()
    }
}

pub(super) fn run_competing(root: &Path) -> BenchResult<()> {
    mkdir(root)?;
    let journal = root.join("journal");
    let responses = root.join("responses");
    mkdir(&journal)?;
    mkdir(&responses)?;
    let m = ld8::module(false, false)?;
    let analysis = observation::analysis(&m)?;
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
    let genesis = genesis_v2_for(&m, policy, seed)?;
    let mut reference = Store::create(Capture::new(InMemoryBackend::new()), &m, genesis.clone())?;
    let mut losing_store = Store::create(
        Capture::with_handoff(JournalBackend::open(&journal)?, true),
        &m,
        genesis,
    )?;
    let origin = reference.history_at(0)?;
    assert_eq!(origin, losing_store.history_at(0)?);
    let finish = request("finish");
    let activate = request("activate");
    for i in 0..8 {
        let input = if i % 2 == 0 { &finish } else { &activate };
        let (want, _, want_head) = original(&mut reference, &m, input)?;
        let (got, _, got_head) = original(&mut losing_store, &m, input)?;
        assert_eq!((want, want_head), (got, got_head));
    }
    let parent = reference.current_history()?;
    assert_eq!(parent, losing_store.current_history()?);
    let mut winning_store =
        Store::open(Capture::with_handoff(JournalBackend::open(&journal)?, true))?;
    let winning_capture = winning_store.backend().last.clone();
    let observer = Store::open(JournalBackend::open(&journal)?)?;
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    let migrations = BTreeMap::new();

    let mut winner_request: Value = serde_json::from_str(&finish)?;
    winner_request["bindings"]["c"]["id"] = json!("c0001");
    let winner_text = winner_request.to_string();
    let (want_bytes, want_bundle, want_history) = original(&mut reference, &m, &winner_text)?;
    let want_call = serde_json::to_value(
        reference
            .backend()
            .last
            .borrow()
            .as_ref()
            .ok_or("reference physical product")?,
    )?;
    let want_full = observation::complete(
        &reference,
        &m,
        &analysis,
        serde_json::from_str(&want_bytes)?,
        serde_json::to_value(&want_bundle)?,
        want_call,
        &parent,
        &want_history,
    )?;

    let t = Instant::now();
    let mut losing = Session::open(
        &mut losing_store,
        &m,
        establish(&origin, &parent, &m, &modules, &migrations),
    )?;
    let losing_establishment_ns = ns(t);
    let t = Instant::now();
    let mut winning = Session::open(
        &mut winning_store,
        &m,
        establish(&origin, &parent, &m, &modules, &migrations),
    )?;
    let winning_establishment_ns = ns(t);
    let t = Instant::now();
    losing.prepare(&decode(&finish)?, NOW, None)?;
    let losing_prepare_ns = ns(t);
    assert_eq!(losing.history(), &parent);
    assert_eq!(losing.status(), SessionStatus::Prepared);
    let t = Instant::now();
    winning.prepare(&decode(&winner_text)?, NOW, None)?;
    let winning_prepare_ns = ns(t);
    assert_eq!(winning.history(), &parent);
    let t = Instant::now();
    let accepted = winning.commit_with_recovery("compete-winner")?;
    let winning_commit_ns = ns(t);
    assert_eq!(accepted.history, want_history);
    let t = Instant::now();
    refusal(
        losing
            .commit_with_recovery("compete-loser")
            .expect_err("obsolete pending action advanced"),
        "SESSION_HISTORY_MOVED",
    )?;
    let losing_rejection_ns = ns(t);
    assert_eq!(losing.status(), SessionStatus::Quarantined);
    assert_eq!(losing.history(), &parent);
    // These are actual Linux device errors after durable event acceptance.
    // The failed sinks never become the successful reply target.
    let mut full = OpenOptions::new().write(true).open("/dev/full")?;
    let t = Instant::now();
    let write_error = winning
        .deliver(&mut full)
        .expect_err("ENOSPC from /dev/full");
    let failed_write_ns = ns(t);
    assert_eq!(write_error.source.raw_os_error(), Some(28));
    assert_eq!(write_error.confirmed.as_deref(), Some(&accepted));
    assert_eq!(winning.status(), SessionStatus::CommittedUndelivered);
    assert_eq!(observer.current_history()?, want_history);

    let mut device = SyncAsFlush {
        target: OpenOptions::new().write(true).open("/dev/null")?,
        bytes: 0,
    };
    let t = Instant::now();
    let flush_error = winning
        .deliver(&mut device)
        .expect_err("EINVAL syncing /dev/null");
    let failed_flush_ns = ns(t);
    assert_eq!(flush_error.source.raw_os_error(), Some(22));
    assert_eq!(device.bytes, want_bytes.len());
    assert_eq!(flush_error.confirmed.as_deref(), Some(&accepted));
    assert_eq!(winning.status(), SessionStatus::CommittedUndelivered);
    assert_eq!(observer.current_history()?, want_history);
    let winner_path = responses.join("winner.json");
    let t = Instant::now();
    {
        let mut sink = Sink::open(&winner_path)?;
        assert_eq!(winning.deliver(&mut sink)?.history, want_history);
        assert_eq!(sink.syncs, 1);
    }
    let winning_delivery_ns = ns(t);
    drop(winning);
    drop(losing);

    let got_bytes = read(&winner_path)?;
    assert_eq!(got_bytes, want_bytes.as_bytes());
    assert_eq!(observer.current_history()?, want_history);
    assert_eq!(winning_store.current_history()?, want_history);
    assert_eq!(losing_store.current_history()?, want_history);
    assert!(
        observer
            .backend()
            .record(want_history.position + 1)?
            .is_none()
    );
    let support: Value =
        serde_json::from_slice(&read(&journal.join("operation-compete-winner.json"))?)?;
    assert_eq!(support["bundle"], serde_json::to_value(&want_bundle)?);
    assert_eq!(support["observation"], want_bytes);
    let refused: Value =
        serde_json::from_slice(&read(&journal.join("operation-compete-loser.json"))?)?;
    assert_eq!(refused["parent"], parent.as_json());
    assert_ne!(refused["bundle"], support["bundle"]);
    let got_call = serde_json::to_value(
        winning_capture
            .borrow()
            .as_ref()
            .ok_or("winner physical product")?,
    )?;
    let extant = observation::complete(
        &observer,
        &m,
        &analysis,
        serde_json::from_slice(&got_bytes)?,
        support["bundle"].clone(),
        got_call,
        &parent,
        &want_history,
    )?;
    let eight = serde_json::to_vec(&extant)?;
    assert_eq!(eight, serde_json::to_vec(&want_full)?);
    write_json(
        &root.join("restart-contract.json"),
        &json!({
            "origin": origin.as_json(), "head": want_history.as_json(), "operation_id": "compete-winner",
            "response_sha256": digest(&got_bytes), "behavior_version": m.behavior_version()
        }),
    )?;
    let result = json!({
        "format": "core038.endpoint152-competing-writers.v1",
        "population":256, "initial_history":8, "predecessor":parent.as_json(), "winner":want_history.as_json(),
        "winning_establishment_ns":winning_establishment_ns, "losing_establishment_ns":losing_establishment_ns,
        "winning_prepare_ns":winning_prepare_ns,"losing_prepare_ns":losing_prepare_ns,"winning_commit_ns":winning_commit_ns,
        "losing_rejection_ns":losing_rejection_ns,"winning_delivery_ns":winning_delivery_ns,
        "failed_write_ns":failed_write_ns,"failed_write_errno":28,
        "failed_flush_ns":failed_flush_ns,"failed_flush_errno":22,
        "bytes_written_before_failed_flush":device.bytes,
        "matched_original_observations":8,"observation_sha256":digest(&eight),"response_sha256":digest(&got_bytes),
        "losing_code":"SESSION_HISTORY_MOVED","losing_support_retained":true,"one_append":true,
        "whole_product_complete":false
    });
    write_json(&root.join("compete-result.json"), &result)?;
    println!("{}", result);
    Ok(())
}

pub(super) fn reconcile_competing(root: &Path) -> BenchResult<()> {
    restart(root)?;
    let t = Instant::now();
    let contract: Value = serde_json::from_slice(&read(&root.join("restart-contract.json"))?)?;
    let origin: HistoryRef = serde_json::from_value(contract["origin"].clone())?;
    let head: HistoryRef = serde_json::from_value(contract["head"].clone())?;
    let m = ld8::module(false, false)?;
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    let migrations = BTreeMap::new();
    let mut store = Store::open(JournalBackend::open(&root.join("journal"))?)?;
    let outcome = Session::recover(
        &mut store,
        &m,
        establish(&origin, &head, &m, &modules, &migrations),
        "compete-loser",
    );
    let error = match outcome {
        Ok(_) => return Err("obsolete operation recovered as accepted".into()),
        Err(error) => error,
    };
    refusal(error, "SESSION_OPERATION_CONFLICT")?;
    let loser_reconciliation_ns = ns(t);
    assert_eq!(store.current_history()?, head);
    assert!(store.backend().record(head.position + 1)?.is_none());
    assert_eq!(
        read(&root.join("responses/restarted.json"))?,
        read(&root.join("responses/winner.json"))?
    );
    let result = json!({
        "format":"core038.endpoint152-competing-fresh-process.v1",
        "loser_code":"SESSION_OPERATION_CONFLICT","loser_reconciliation_ns":loser_reconciliation_ns,
        "winner_exact_response":true,"no_append":true,"head":head.as_json(),"whole_product_complete":false
    });
    write_json(&root.join("compete-restart.json"), &result)?;
    println!("{}", result);
    Ok(())
}
