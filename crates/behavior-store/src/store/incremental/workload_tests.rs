#![allow(clippy::unwrap_used)]
use super::*;
use crate as store_api;
#[path = "../../../tests/support/global_workload.rs"]
pub(super) mod global_workload;

#[test]
fn global_reference_reconstructs_complete_workload_observations() {
    for rule in ["none", "true", "count", "unsupported"] {
        for workload in ["create", "update", "unrelated", "warm", "reopen"] {
            let normal = global_workload::run(3, 2, rule, workload);
            let reference = with_reference(true, || global_workload::run(3, 2, rule, workload));
            assert_eq!(
                normal["observations_digest"], reference["observations_digest"],
                "{rule}/{workload}"
            );
            assert_eq!(normal["observation_bytes"], reference["observation_bytes"]);
        }
    }
    let normal = global_workload::run_scaled(3, 2, "count", "create", 2, 3);
    let reference = with_reference(true, || {
        global_workload::run_scaled(3, 2, "count", "create", 2, 3)
    });
    assert_eq!(
        normal["observations_digest"],
        reference["observations_digest"]
    );
    assert_eq!(normal["final_e_members"], 7);
}

#[test]
#[ignore = "explicit sequential 029 full-reference diagnostic; public example measures production timing"]
fn controlled_global_reference_growth() {
    let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../specs/029-incremental-global-validation/benchmarks/corpus.json");
    let cases: Vec<(usize, usize, String, String, usize, usize)> =
        serde_json::from_str(&std::fs::read_to_string(path).unwrap()).unwrap();
    assert!(!cases.is_empty());
    for (n, steps, rule, workload, batch, rules) in cases {
        let mut result = with_reference(true, || {
            global_workload::run_scaled(n, steps, &rule, &workload, batch, rules)
        });
        result["strategy"] = json!("full-reference");
        eprintln!("GLOBAL_029 {result}");
    }
}

#[test]
#[ignore = "explicit sequential 029 reference pilot before acceptance-profile freeze"]
fn controlled_global_reference_pilot() {
    for n in [16, 512, 8192] {
        let mut result = with_reference(true, || global_workload::run(n, 8, "count", "create"));
        result["strategy"] = json!("full-reference");
        eprintln!("GLOBAL_029 {result}");
    }
    let mut result = with_reference(true, || {
        global_workload::run_scaled(512, 8, "count", "create", 8, 4)
    });
    result["strategy"] = json!("full-reference");
    eprintln!("GLOBAL_029 {result}");
}

#[cfg(feature = "validation-work")]
#[test]
fn global_work_counts_include_internal_core_validation() {
    let (m, s) = global_fixtures::store(global_fixtures::Global::AtMost(1000), 3);
    behavior_core::eval::work::reset();
    s.validate_snapshot_full(&m, 0).unwrap();
    let direct = behavior_core::eval::work::read();
    assert_eq!(direct.snapshot_rows, 3);
    assert!(direct.decoded_rows >= 3);
    assert_eq!(direct.backend_enumerations, 2);
    assert_eq!(direct.backend_members, 3);
    assert_eq!(direct.backend_versions, 3);
    behavior_core::eval::work::reset();
    let evaluated = with_reference(true, || {
        s.evaluate(
            &m,
            "set",
            &BTreeMap::from([("e".into(), "e0".into())]),
            &json!({"n":2}),
            &json!({}),
            "2026-10-25T12:00:00Z",
            None,
        )
        .unwrap()
    });
    assert_eq!(evaluated.record["result"], "ALLOW");
    let internal = behavior_core::eval::work::read();
    assert_eq!(internal.child_rows, 3);
    assert!(internal.snapshot_rows >= 3);
    assert!(internal.provider_rows >= 3);
}

#[cfg(feature = "validation-work")]
#[test]
fn supported_global_cycles_do_not_revalidate_unchanged_rows() {
    let mut failures = Vec::new();
    for n in [1, 16, 128, 512] {
        for global in [
            global_fixtures::Global::True,
            global_fixtures::Global::AtMost(1000),
        ] {
            for create in [false, true] {
                let (m, mut s) = global_fixtures::store(global, n);
                let bindings = BTreeMap::from([("e".into(), "e0".into())]);
                s.evaluate(
                    &m,
                    "set",
                    &bindings,
                    &json!({"n":1}),
                    &json!({}),
                    "2026-10-25T12:00:00Z",
                    None,
                )
                .unwrap();
                behavior_core::eval::work::reset();
                behavior_core::eval::work::allowed_rows(if create {
                    vec![("E".into(), "new".into())]
                } else {
                    vec![("E".into(), "e0".into())]
                });
                let e = if create {
                    s.evaluate(
                        &m,
                        "create",
                        &BTreeMap::new(),
                        &json!({"id":"new"}),
                        &json!({}),
                        "2026-10-25T12:00:00Z",
                        None,
                    )
                    .unwrap()
                } else {
                    s.evaluate(
                        &m,
                        "set",
                        &bindings,
                        &json!({"n":2}),
                        &json!({}),
                        "2026-10-25T12:00:00Z",
                        None,
                    )
                    .unwrap()
                };
                assert_eq!(e.record["result"], "ALLOW");
                let bundle = e.bundle.unwrap();
                s.commit(&m, &bundle.evaluated_state, &bundle).unwrap();
                behavior_core::eval::work::allowed_rows([("E".into(), "e0".into())]);
                let drain = s
                    .evaluate(
                        &m,
                        "set",
                        &bindings,
                        &json!({"n":1}),
                        &json!({}),
                        "2026-10-25T12:00:00Z",
                        None,
                    )
                    .unwrap();
                assert_eq!(drain.record["result"], "ALLOW");
                let w = behavior_core::eval::work::read();
                assert_eq!(
                    w.unrelated_row_checks, 0,
                    "unrelated validation in {global:?}/create={create}: {w:?}"
                );
                eprintln!("GLOBAL_029_WORK n={n} {global:?}, create={create}: {w:?}");
                if w.snapshot_rows > 4 || w.predicate_evaluations > 32 {
                    failures.push(format!("{global:?}, create={create}: {w:?}"));
                }
            }
        }
    }
    assert!(failures.is_empty(), "{}", failures.join("\n"));
}
#[test]
fn reference_control_reconstructs_parent_and_complete_child() {
    let s = tests::seeded(3);
    let m = tests::module();
    let at = s.current().unwrap();
    let schema = s.genesis_schema.clone();
    let mut writer = tests::seeded(3);
    let e = writer
        .evaluate(
            &m,
            "set",
            &BTreeMap::from([("e".into(), "e0".into())]),
            &serde_json::json!({}),
            &serde_json::json!({}),
            "2026-09-27T12:00:00Z",
            None,
        )
        .unwrap();
    let b = e.bundle.unwrap();
    writer.commit(&m, &b.evaluated_state, &b).unwrap();
    let record = writer.backend.record(1).unwrap().unwrap();
    reset_work();
    with_reference(true, || {
        s.validate_snapshot(&m, &at, &schema).unwrap();
        s.validate_incremental_child(&m, &at, &schema, &record)
            .unwrap();
    });
    assert_eq!(work().full_parent, 1);
    assert_eq!(work().full_child, 1);
    assert_eq!(work().universe, 2);
    assert_eq!(work().rows, 6);
    reset_work();
    s.validate_incremental_child(&m, &at, &schema, &record)
        .unwrap();
    assert_eq!(work().universe, 0);
    assert_eq!(work().unchanged_rows, 0);
}

use crate::InMemoryBackend;
use serde_json::json;
use std::cell::Cell;
use std::time::Instant;
#[derive(Default)]
struct Counting {
    inner: InMemoryBackend,
    reads: Cell<usize>,
}
impl Counting {
    fn count(&self) {
        self.reads.set(self.reads.get() + 1);
    }
}
impl Backend for Counting {
    fn genesis(&self) -> Result<Option<Genesis>, BackendError> {
        self.count();
        self.inner.genesis()
    }
    fn head(&self) -> Result<Option<Head>, BackendError> {
        self.count();
        self.inner.head()
    }
    fn create(
        &mut self,
        g: &Genesis,
        h: &Head,
        s: &[EntityVersion],
        r: &[RefChange],
    ) -> Result<(), BackendError> {
        self.inner.create(g, h, s, r)
    }
    fn version_at(&self, k: &EntityKey, p: u64) -> Result<Option<EntityVersion>, BackendError> {
        self.count();
        self.inner.version_at(k, p)
    }
    fn version(&self, k: &EntityKey, r: u64) -> Result<Option<EntityVersion>, BackendError> {
        self.count();
        self.inner.version(k, r)
    }
    fn record(&self, p: u64) -> Result<Option<TransitionRecord>, BackendError> {
        self.count();
        self.inner.record(p)
    }
    fn removed_at(&self, k: &EntityKey) -> Result<Option<u64>, BackendError> {
        self.count();
        self.inner.removed_at(k)
    }
    fn incoming_at(&self, k: &EntityKey, p: u64) -> Result<Vec<RefEdge>, BackendError> {
        self.count();
        self.inner.incoming_at(k, p)
    }
    fn keys_at(&self, t: &str, p: u64) -> Result<Vec<EntityKey>, BackendError> {
        self.count();
        self.inner.keys_at(t, p)
    }
    fn used_at(&self, k: &EntityKey, p: u64) -> Result<bool, BackendError> {
        self.count();
        self.inner.used_at(k, p)
    }
    fn commit(
        &mut self,
        e: &str,
        v: &[EntityVersion],
        r: &[EntityKey],
        f: &[RefChange],
        t: &TransitionRecord,
        h: &Head,
    ) -> Result<CasOutcome, BackendError> {
        self.inner.commit(e, v, r, f, t, h)
    }
}
fn work_json(w: Work) -> Json {
    json!({"universe":w.universe,"rows":w.rows,"unchanged_rows":w.unchanged_rows,"full_parent":w.full_parent,"full_child":w.full_child})
}

#[test]
#[ignore = "sequential release workload evidence, no semantic latency threshold"]
fn controlled_10000_pairs() {
    let mut wire = tests::wire();
    let l = json!({"file":"bench.beh","line":1});
    wire["actions"][0]["params"]
        .as_array_mut()
        .unwrap()
        .push(json!({"name":"n","role":"input","type":{"t":"int"}}));
    wire["actions"][0]["effects"][0]["value"] = json!({"op":"param","param":"n","loc":l});
    wire["actions"].as_array_mut().unwrap().push(json!({"name":"create","loc":l,"params":[{"name":"id","role":"input","type":{"t":"id","entity":"E"}}],"effects":[{"create":"E","id":{"op":"param","param":"id","loc":l},"fields":{"x":{"op":"lit","type":{"t":"int"},"value":1,"loc":l},"y":{"op":"lit","type":{"t":"int"},"value":2,"loc":l}},"loc":l}],"preconditions":[],"postconditions":[]}));
    let m = behavior_core::admit(&wire.to_string()).unwrap();
    assert!(dependency::local_module(&m));
    let mut outcomes = BTreeMap::new();
    for reference in [false, true] {
        for workload in ["warm", "update_read", "create_read"] {
            let setup = Instant::now();
            let seed = (0..10000)
                .map(|i| crate::documents::SeedEntity {
                    entity: "E".into(),
                    value: json!({"id":format!("e{i}"),"x":1,"y":2}),
                })
                .collect();
            let mut s = Store::create(
                Counting::default(),
                &m,
                genesis_for(&m, crate::documents::EvidencePolicy::none(), seed),
            )
            .unwrap();
            eprintln!(
                "CONTROLLED_SETUP {}",
                json!({"reference":reference,"workload":workload,"setup_ms":setup.elapsed().as_secs_f64()*1000.0})
            );
            let mut results = Vec::new();
            with_reference(reference, || {
                for i in 0..30 {
                    s.backend.reads.set(0);
                    reset_work();
                    let pair = Instant::now();
                    let mut write_ms = 0.0;
                    let mut event = Json::Null;
                    if workload != "warm" {
                        let start = Instant::now();
                        let (action, bindings, input) = if workload == "update_read" {
                            (
                                "set",
                                BTreeMap::from([("e".into(), "e0".into())]),
                                json!({"n":i+2}),
                            )
                        } else {
                            ("create", BTreeMap::new(), json!({"id":format!("new{i}")}))
                        };
                        let e = s
                            .evaluate(
                                &m,
                                action,
                                &bindings,
                                &input,
                                &json!({}),
                                "2026-09-27T12:00:00Z",
                                None,
                            )
                            .unwrap();
                        let b = e.bundle.unwrap();
                        let c = s.commit(&m, &b.evaluated_state, &b).unwrap();
                        write_ms = start.elapsed().as_secs_f64() * 1000.0;
                        event = json!({"decision":e.record,"bundle":b,"record_id":c.record_id,"state":c.result_state});
                    }
                    let read = Instant::now();
                    let r = s
                        .read(
                            &m,
                            &ReadSource::Declared("ratio".into()),
                            &BTreeMap::from([("e".into(), "e0".into())]),
                            &json!({}),
                            &json!({}),
                            None,
                        )
                        .unwrap();
                    let read_ms = read.elapsed().as_secs_f64() * 1000.0;
                    let pair_ms = pair.elapsed().as_secs_f64() * 1000.0;
                    let measured_work = work();
                    let reads = s.backend.reads.get();
                    if !reference {
                        assert_eq!(measured_work.universe, 0);
                        assert_eq!(measured_work.unchanged_rows, 0);
                    } else if workload != "warm" {
                        assert_eq!(measured_work.full_child, 1);
                    }
                    results.push(json!({"event":event,"read":r.record.to_json_string()}));
                    eprintln!(
                        "CONTROLLED_015 {}",
                        json!({"reference":reference,"workload":workload,"sample":i,"write_ms":write_ms,"read_ms":read_ms,"pair_ms":pair_ms,"backend_reads":reads,"validation":work_json(measured_work)})
                    );
                }
            });
            if reference {
                assert_eq!(outcomes.get(workload).unwrap(), &results);
            } else {
                outcomes.insert(workload, results);
            }
        }
    }
    eprintln!("CONTROLLED_PARITY true");
}

#[test]
fn frozen_evaluation_profile_and_failure_controls_are_required() {
    let directory = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../specs/029-incremental-global-validation/benchmarks");
    let result = std::process::Command::new("python3")
        .args(["-m", "unittest", "discover", "-s"])
        .arg(directory)
        .args(["-p", "test_*.py"])
        .output()
        .unwrap();
    assert!(
        result.status.success(),
        "{}\n{}",
        String::from_utf8_lossy(&result.stdout),
        String::from_utf8_lossy(&result.stderr)
    );
}

#[cfg(feature = "validation-work")]
#[test]
fn invocation_session_reuses_checked_parent_without_unrelated_revalidation() {
    fn run(
        n: usize,
        global: global_fixtures::Global,
        reference: bool,
    ) -> (serde_json::Value, behavior_core::eval::work::Work) {
        with_reference(reference, || {
            let (m, mut store) = global_fixtures::store(global, n);
            let origin = store.current_history().unwrap();
            let modules = BTreeMap::new();
            let migrations = BTreeMap::new();
            let mut session = crate::store::session::Session::open(
                &mut store,
                &m,
                crate::store::session::Establishment {
                    expected_origin: &origin,
                    expected_head: &origin,
                    origin_program: &m,
                    historical_modules: &modules,
                    migrations: &migrations,
                    legacy_migration_evidence: None,
                },
            )
            .unwrap();
            behavior_core::eval::work::reset();
            behavior_core::eval::work::allowed_rows([("E".into(), "e0".into())]);
            let mut observations = Vec::new();
            for value in [2, 1] {
                let requested = behavior_core::invocation::RequestedInvocation::decode(
                    &json!({"format":"behavior.invocation.v1", "capability":"set",
                        "bindings":{"e":{"entity":"E","id":"e0"}},
                        "input":{"n":value},"context":{}})
                    .to_string(),
                )
                .unwrap()
                .0
                .unwrap();
                let before = session.history().clone();
                let record = session
                    .prepare(&requested, "2026-10-25T12:00:00Z", None)
                    .unwrap();
                assert_eq!(record.inner_record().unwrap()["result"], "ALLOW");
                let original = record.to_json_string();
                let diagnostics = record.diagnostics().clone();
                let confirmed = session.commit().unwrap();
                let mut delivered = Vec::new();
                session.deliver(&mut delivered).unwrap();
                assert_eq!(delivered, original.as_bytes());
                assert_eq!(
                    session.status(),
                    crate::store::session::SessionStatus::Ready
                );
                observations.push(json!({"before":before,"invocation":original,
                    "diagnostics":diagnostics,"delivered":delivered,
                    "commit":{"record_id":confirmed.publication.record_id,
                        "result_state":confirmed.publication.result_state,
                        "already":confirmed.publication.already,
                        "evidence_trust":confirmed.publication.evidence_trust},
                    "history":confirmed.history,"continuation_current":confirmed.continuation_current}));
            }
            let work = behavior_core::eval::work::read();
            behavior_core::eval::work::reset();
            drop(session);
            let head = store.current_history().unwrap();
            let events = (1..=2)
                .map(|p| store.backend().record(p).unwrap().unwrap())
                .collect::<Vec<_>>();
            let seed = store.export_seed_at(&m, &head).unwrap();
            (
                json!({"observations":observations,"events":events,"head":head,"seed":seed}),
                work,
            )
        })
    }
    let mut failures = Vec::new();
    for n in [1, 16, 128] {
        for global in [
            global_fixtures::Global::True,
            global_fixtures::Global::AtMost(1000),
        ] {
            let (actual, work) = run(n, global, false);
            let (reference, reference_work) = run(n, global, true);
            pretty_assertions::assert_eq!(actual, reference);
            eprintln!(
                "INVOCATION_REUSE_WORK n={n} {global:?} actual={work:?} reference={reference_work:?}"
            );
            if n > 1 {
                assert!(reference_work.unrelated_row_checks > 0);
            }
            if work.unrelated_row_checks != 0 || work.snapshot_rows > 4 {
                failures.push(format!("n={n} {global:?}: {work:?}"));
            }
        }
    }
    assert!(failures.is_empty(), "{}", failures.join("\n"));
}

#[test]
fn prepared_invocation_preserves_owned_deep_context_errors() {
    let mut nested = json!(true);
    for _ in 0..160 {
        nested = json!({"nested":nested});
    }
    let context = json!({"unexpected":nested});
    // Host-supplied context is already a value. A second text parse would
    // introduce this rejection before the evaluator's original context error.
    assert!(serde_json::from_str::<serde_json::Value>(&context.to_string()).is_err());
    let intent = json!({"format":"behavior.capability_intent.v1","capability":"set",
        "bindings":{"e":{"entity":"E","id":"e0"}},"input":{"n":2}})
    .to_string();
    let mut observations = Vec::new();
    for reference in [true, false] {
        with_reference(reference, || {
            let (m, store) = global_fixtures::store(global_fixtures::Global::True, 16);
            let before = store.current_history().unwrap();
            let result = store
                .invoke_intent(&m, &intent, &context, "2026-10-25T12:00:00Z", None)
                .unwrap();
            assert!(result.bundle.is_none());
            let inner = result.record.inner_record().unwrap();
            assert_eq!(inner["result"], "INVALID_INPUT");
            assert_eq!(inner["context"], context);
            assert_eq!(store.current_history().unwrap(), before);
            observations.push(json!({"record":result.record.as_json(),
                "diagnostics":result.record.diagnostics(),"history":before}));
        });
    }
    pretty_assertions::assert_eq!(observations[0], observations[1]);
}

#[path = "../../../tests/support/ld8_fixture.rs"]
mod ld8_fixture;

#[cfg(feature = "validation-work")]
#[test]
fn actual_ld8_invocation_retains_prepared_basis_and_local_work() {
    let m = ld8_fixture::module(false, false).unwrap();
    assert_eq!(
        m.behavior_version(),
        "sha256:f54560a37b47ca3e97826a78ab142b1a6870dc98d3c19076f2b73096780dc211"
    );
    eprintln!(
        "LD8_REUSE_ELIGIBILITY core_supported={} store_supported={} constraints={} invariants={} globals={}",
        behavior_core::eval::prepared::supports(&m),
        dependency::supported_module(&m),
        m.constraints().len(),
        m.invariants().len(),
        m.global_invariants().len()
    );
    let policy = behavior_verify::governance::trusted::EvidencePolicyV2::from_json(
        r#"{"format":"behavior.evidence_policy.v2","require":"none","trusted_authorities":[],"execution_policies":[]}"#).unwrap();
    // Match the frozen endpoint cell: 128 independent Parent/Child pairs.
    let mut seed = vec![];
    for i in 0..128 {
        let parent = format!("p{i:04}");
        seed.push(crate::documents::SeedEntity {
            entity: "Parent".into(),
            value: json!({"id":parent,"phase":"Open"}),
        });
        seed.push(crate::documents::SeedEntity {
            entity: "Child".into(),
            value: json!({"id":format!("c{i:04}"),"owner":parent,"phase":"Active"}),
        });
    }
    let genesis = crate::store::genesis_v2_for(&m, policy, seed).unwrap();
    let mut store = Store::create(InMemoryBackend::new(), &m, genesis).unwrap();
    let origin = store.current_history().unwrap();
    let request = |action: &str| {
        behavior_core::invocation::RequestedInvocation::decode(
        &if action=="finish" { json!({"format":"behavior.invocation.v1","capability":action,
            "bindings":{"c":{"entity":"Child","id":"c0000"}},"input":{},"context":{}}) }
        else { json!({"format":"behavior.invocation.v1","capability":action,
            "bindings":{"c":{"entity":"Child","id":"c0000"},"p":{"entity":"Parent","id":"p0000"}},"input":{},"context":{}}) }.to_string()).unwrap().0.unwrap()
    };
    for i in 0..8 {
        let evaluated = store
            .invoke(
                &m,
                &request(if i % 2 == 0 { "finish" } else { "activate" }),
                "2026-10-18T00:00:00Z",
                None,
                None,
            )
            .unwrap();
        let bundle = evaluated.bundle.unwrap();
        store.commit(&m, &bundle.evaluated_state, &bundle).unwrap();
    }
    let head = store.current_history().unwrap();
    let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
    let migrations = BTreeMap::new();
    {
        let mut session = crate::store::session::Session::open(
            &mut store,
            &m,
            crate::store::session::Establishment {
                expected_origin: &origin,
                expected_head: &head,
                origin_program: &m,
                historical_modules: &modules,
                migrations: &migrations,
                legacy_migration_evidence: None,
            },
        )
        .unwrap();
        crate::documents::candidate_memo::reset_normalization_work();
        behavior_core::eval::work::reset();
        behavior_core::eval::work::allowed_rows([("Child".into(), "c0000".into())]);
        let observed = session
            .prepare(&request("finish"), "2026-10-18T00:00:00Z", None)
            .unwrap();
        assert_eq!(observed.inner_record().unwrap()["result"], "ALLOW");
    }
    let normalizations = crate::documents::candidate_memo::normalization_work();
    let work = behavior_core::eval::work::read();
    behavior_core::eval::work::reset();
    let cache = store.validation_cache().unwrap();
    let prepared = cache.as_ref().is_some_and(|c| c.prepared.is_some());
    let checked = cache.as_ref().is_some_and(|c| c.checked.is_some());
    eprintln!("LD8_REUSE_ACTUAL prepared={prepared} checked={checked} work={work:?}");
    assert!(
        prepared && checked,
        "actual LD8 invocation has no usable prepared basis"
    );
    assert_eq!(
        normalizations, 1,
        "fresh candidate must normalize exactly once"
    );
    assert_eq!(
        work.record_parse_calls, 0,
        "existing decision was textually reparsed: {work:?}"
    );
    assert_eq!(
        work.strict_decode_calls, 1,
        "only the newly supplied host request should decode text: {work:?}"
    );
    assert_eq!(
        work.unrelated_row_checks, 0,
        "LD8 still revalidates unrelated rows: {work:?}"
    );
    assert_eq!(
        work.snapshot_rows, 0,
        "LD8 still reconstructs a full snapshot: {work:?}"
    );
}

#[cfg(all(feature = "validation-work", target_os = "linux"))]
#[test]
fn recovery_publication_reuses_exact_checked_invocation() {
    fn run(reference: bool) -> (Json, Vec<behavior_core::eval::work::Work>, usize) {
        with_reference(reference, || {
            use crate::recovery::RecoveryBackend;
            use std::os::unix::fs::PermissionsExt;
            use std::sync::atomic::{AtomicU64, Ordering};
            static NEXT: AtomicU64 = AtomicU64::new(0);
            struct Root(std::path::PathBuf);
            impl Drop for Root {
                fn drop(&mut self) {
                    std::fs::remove_dir_all(&self.0).unwrap();
                }
            }
            let root = Root(std::env::temp_dir().join(format!(
                "core038-recovery-reuse-{}-{}",
                std::process::id(),
                NEXT.fetch_add(1, Ordering::Relaxed)
            )));
            std::fs::create_dir(&root.0).unwrap();
            std::fs::set_permissions(&root.0, std::fs::Permissions::from_mode(0o700)).unwrap();
            let module = ld8_fixture::module(false, false).unwrap();
            let mut seed = vec![];
            for i in 0..128 {
                let parent = format!("p{i:04}");
                seed.push(crate::documents::SeedEntity {
                    entity: "Parent".into(),
                    value: json!({"id":parent,"phase":"Open"}),
                });
                seed.push(crate::documents::SeedEntity {
                    entity: "Child".into(),
                    value: json!({"id":format!("c{i:04}"),"owner":parent,"phase":"Active"}),
                });
            }
            let policy = behavior_verify::governance::trusted::EvidencePolicyV2::from_json(
                r#"{"format":"behavior.evidence_policy.v2","require":"none","trusted_authorities":[],"execution_policies":[]}"#).unwrap();
            let genesis = crate::store::genesis_v2_for(&module, policy, seed).unwrap();
            let mut store = Store::create(
                crate::journal::JournalBackend::open(&root.0).unwrap(),
                &module,
                genesis,
            )
            .unwrap();
            let origin = store.current_history().unwrap();
            let request = |action: &str| {
                let bindings = if action == "finish" {
                    json!({"c":{"entity":"Child","id":"c0000"}})
                } else {
                    json!({"c":{"entity":"Child","id":"c0000"},"p":{"entity":"Parent","id":"p0000"}})
                };
                behavior_core::invocation::RequestedInvocation::decode(
                    &json!({
                    "format":"behavior.invocation.v1","capability":action,
                    "bindings":bindings,"input":{},"context":{}})
                    .to_string(),
                )
                .unwrap()
                .0
                .unwrap()
            };
            const NOW: &str = "2026-10-18T00:00:00Z";
            for i in 0..8 {
                let evaluated = store
                    .invoke(
                        &module,
                        &request(if i % 2 == 0 { "finish" } else { "activate" }),
                        NOW,
                        None,
                        None,
                    )
                    .unwrap();
                let bundle = evaluated.bundle.unwrap();
                store
                    .commit(&module, &bundle.evaluated_state, &bundle)
                    .unwrap();
            }
            let head = store.current_history().unwrap();
            let modules = BTreeMap::from([(module.behavior_version(), module.clone())]);
            let migrations = BTreeMap::new();
            let mut observed = vec![];
            let mut works = vec![];
            let establishment_normalizations;
            {
                crate::documents::candidate_memo::reset_normalization_work();
                let mut session = crate::store::session::Session::open(
                    &mut store,
                    &module,
                    crate::store::session::Establishment {
                        expected_origin: &origin,
                        expected_head: &head,
                        origin_program: &module,
                        historical_modules: &modules,
                        migrations: &migrations,
                        legacy_migration_evidence: None,
                    },
                )
                .unwrap();
                establishment_normalizations =
                    crate::documents::candidate_memo::normalization_work();
                for (id, action) in [("reuse-first", "finish"), ("reuse-second", "activate")] {
                    let observation = session.prepare(&request(action), NOW, None).unwrap();
                    let text = observation.to_json_string();
                    let diagnostics = observation.diagnostics().clone();
                    behavior_core::eval::work::reset();
                    behavior_core::eval::work::allowed_rows([
                        ("Child".into(), "c0000".into()),
                        ("Parent".into(), "p0000".into()),
                    ]);
                    crate::documents::candidate_memo::reset_normalization_work();
                    let confirmed = session.commit_with_recovery(id).unwrap();
                    if !reference {
                        assert!(
                            crate::documents::candidate_memo::normalization_work() <= 2,
                            "resident commit repeatedly normalizes the same candidate"
                        );
                    }
                    works.push(behavior_core::eval::work::read());
                    behavior_core::eval::work::reset();
                    let mut delivered = Vec::new();
                    session.deliver(&mut delivered).unwrap();
                    assert_eq!(delivered, text.as_bytes());
                    observed.push(json!({"id":id,"invocation":text,"diagnostics":diagnostics,
                        "delivered":delivered,"commit":{"record_id":confirmed.publication.record_id,
                            "result_state":confirmed.publication.result_state,"already":confirmed.publication.already,
                            "evidence_trust":confirmed.publication.evidence_trust},
                        "history":confirmed.history,"continuation_current":confirmed.continuation_current}));
                }
            }
            let head = store.current_history().unwrap();
            let events = (1..=head.position)
                .map(|p| store.backend().record(p).unwrap().unwrap())
                .collect::<Vec<_>>();
            let supports = ["reuse-first", "reuse-second"]
                .map(|id| store.backend().load_operation(id).unwrap().unwrap());
            let post = store.export_seed_at(&module, &head).unwrap();
            (
                json!({"observations":observed,"events":events,"support":supports,"head":head,"seed":post}),
                works,
                establishment_normalizations,
            )
        })
    }
    let (actual, works, establishment_normalizations) = run(false);
    let (reference, reference_works, reference_establishment_normalizations) = run(true);
    pretty_assertions::assert_eq!(actual, reference);
    assert!(
        establishment_normalizations > 0
            && establishment_normalizations * 5 <= reference_establishment_normalizations * 4,
        "prefix normalization was not reused: {establishment_normalizations} versus {reference_establishment_normalizations}"
    );
    for (step, (work, original)) in works.iter().zip(&reference_works).enumerate() {
        eprintln!("RECOVERY_REUSE_WORK step={step} actual={work:?} reference={original:?}");
        assert!(
            original.unrelated_row_checks > 0,
            "missing full-reference positive control"
        );
    }
    assert!(
        works.iter().all(|w| w.record_parse_calls <= 2),
        "resident commit repeatedly normalizes the same candidate: {works:?}"
    );
    assert!(
        works.iter().all(|w| w.unrelated_row_checks == 0),
        "resident response publication repeats unrelated semantic validation: {works:?}"
    );
}

#[cfg(feature = "validation-work")]
#[test]
fn candidate_normalization_scopes_preserve_validation_and_isolate_stores() {
    use crate::documents::candidate_memo;
    let module = ld8_fixture::module(false, false).unwrap();
    let policy = behavior_verify::governance::trusted::EvidencePolicyV2::from_json(
        r#"{"format":"behavior.evidence_policy.v2","require":"none","trusted_authorities":[],"execution_policies":[]}"#).unwrap();
    let seed = vec![
        crate::documents::SeedEntity {
            entity: "Parent".into(),
            value: json!({"id":"p0000","phase":"Open"}),
        },
        crate::documents::SeedEntity {
            entity: "Child".into(),
            value: json!({"id":"c0000","owner":"p0000","phase":"Active"}),
        },
    ];
    let genesis = crate::store::genesis_v2_for(&module, policy, seed).unwrap();
    let store = Store::create(InMemoryBackend::new(), &module, genesis).unwrap();
    let requested=behavior_core::invocation::RequestedInvocation::decode(&json!({"format":"behavior.invocation.v1",
        "capability":"finish","bindings":{"c":{"entity":"Child","id":"c0000"}},"input":{},"context":{}}).to_string()).unwrap().0.unwrap();
    let bundle = store
        .invoke(&module, &requested, "2026-10-18T00:00:00Z", None, None)
        .unwrap()
        .bundle
        .unwrap();
    let expected = bundle.governance_candidate().unwrap().as_json();
    let a = candidate_memo::new();
    let b = candidate_memo::new();
    {
        let _a = candidate_memo::scope(Some(&a));
        behavior_core::eval::work::reset();
        candidate_memo::reset_normalization_work();
        assert_eq!(bundle.governance_candidate().unwrap().as_json(), expected);
        assert_eq!(candidate_memo::normalization_work(), 1);
        behavior_core::eval::work::reset();
        candidate_memo::reset_normalization_work();
        assert_eq!(bundle.governance_candidate().unwrap().as_json(), expected);
        assert_eq!(candidate_memo::normalization_work(), 0);
        {
            let _b = candidate_memo::scope(Some(&b));
            behavior_core::eval::work::reset();
            candidate_memo::reset_normalization_work();
            assert_eq!(bundle.governance_candidate().unwrap().as_json(), expected);
            assert_eq!(
                candidate_memo::normalization_work(),
                1,
                "another Store warmed this Store's memo"
            );
        }
        behavior_core::eval::work::reset();
        candidate_memo::reset_normalization_work();
        assert_eq!(bundle.governance_candidate().unwrap().as_json(), expected);
        assert_eq!(
            candidate_memo::normalization_work(),
            0,
            "nested scope did not restore its predecessor"
        );
        let mut wrong = bundle.clone();
        wrong.transition_hash =
            "sha256:0000000000000000000000000000000000000000000000000000000000000000".into();
        assert_eq!(wrong.governance_candidate().unwrap().as_json(), expected);
        assert!(
            wrong.hash().is_err(),
            "cached normalization authorized a supplied transition hash"
        );
        let mut wrong = bundle.clone();
        wrong.evaluated_state.position += 1;
        let error = wrong.governance_candidate().unwrap_err().to_string();
        {
            let _none = candidate_memo::scope(None);
            assert_eq!(wrong.governance_candidate().unwrap_err().to_string(), error);
        }
        let mut wrong = bundle.clone();
        wrong.record["result"] = json!("DENY");
        let error = wrong.governance_candidate().unwrap_err().to_string();
        {
            let _none = candidate_memo::scope(None);
            assert_eq!(wrong.governance_candidate().unwrap_err().to_string(), error);
        }
        let mut changed = bundle.clone();
        // A non-origin parent may name another well-formed historical record.
        // Position zero must keep its genesis anchor, as the original validator requires.
        changed.evaluated_state.position = 1;
        changed.evaluated_history.as_mut().unwrap().position = 1;
        for byte in ["1", "2", "3"] {
            changed.evaluated_history.as_mut().unwrap().record =
                format!("sha256:{}", byte.repeat(64));
            behavior_core::eval::work::reset();
            candidate_memo::reset_normalization_work();
            let actual = changed.governance_candidate().unwrap().as_json();
            assert_eq!(
                candidate_memo::normalization_work(),
                1,
                "changed complete content used a cached claim"
            );
            let _none = candidate_memo::scope(None);
            assert_eq!(actual, changed.governance_candidate().unwrap().as_json());
        }
        behavior_core::eval::work::reset();
        candidate_memo::reset_normalization_work();
        assert_eq!(bundle.governance_candidate().unwrap().as_json(), expected);
        assert_eq!(
            candidate_memo::normalization_work(),
            1,
            "entry budget did not evict old content"
        );
    }
    behavior_core::eval::work::reset();
    candidate_memo::reset_normalization_work();
    assert_eq!(bundle.governance_candidate().unwrap().as_json(), expected);
    assert_eq!(
        candidate_memo::normalization_work(),
        1,
        "standalone validation inherited a Store scope"
    );
    behavior_core::eval::work::reset();
    candidate_memo::reset_normalization_work();
}
