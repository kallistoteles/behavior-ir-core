use behavior_core::RefEdge;
use behavior_core::invocation::RequestedInvocation;
use behavior_core::semantic::module::Module;
use behavior_store::documents::{
    EntityKey, EntityVersion, Genesis, Head, RefChange, TransitionRecord,
};
use behavior_store::journal::JournalBackend;
use behavior_store::store::HashedTransition;
use behavior_store::{Backend, BackendError, CasOutcome, InMemoryBackend, Store};
use serde_json::{Value, json};
use std::fs;
use std::os::unix::fs::DirBuilderExt;
use std::path::Path;
use std::sync::Arc;
use std::time::Instant;

type Result<T> = std::result::Result<T, BackendError>;
const NOW: &str = "2026-10-18T00:00:00Z";

#[derive(Clone, Copy)]
struct Observation {
    apply_ns: u128,
    same_record: bool,
}

struct Witness<B, const REUSE: bool> {
    inner: B,
    last: Option<Observation>,
}

macro_rules! reads {
    ($(fn $name:ident(&self $(,$arg:ident:$ty:ty)*) -> $out:ty;)*) => {
        $(fn $name(&self $(,$arg:$ty)*) -> $out { self.inner.$name($($arg),*) })*
    }
}

impl<B: Backend, const REUSE: bool> Backend for Witness<B, REUSE> {
    reads! {
        fn genesis(&self) -> Result<Option<Genesis>>;
        fn head(&self) -> Result<Option<Head>>;
        fn version_at(&self, key:&EntityKey, position:u64) -> Result<Option<EntityVersion>>;
        fn version(&self, key:&EntityKey, revision:u64) -> Result<Option<EntityVersion>>;
        fn record(&self, position:u64) -> Result<Option<TransitionRecord>>;
        fn record_shared(&self, position:u64) -> Result<Option<Arc<TransitionRecord>>>;
        fn removed_at(&self, key:&EntityKey, position:u64) -> Result<Option<u64>>;
        fn incoming_at(&self, key:&EntityKey, position:u64) -> Result<Vec<RefEdge>>;
        fn keys_at(&self, entity:&str, position:u64) -> Result<Vec<EntityKey>>;
        fn keys_by_field_at(&self, entity:&str, field:&str, value:&Value, position:u64) -> Result<Option<Vec<EntityKey>>>;
        fn used_at(&self, key:&EntityKey, position:u64) -> Result<bool>;
    }

    fn create(
        &mut self,
        genesis: &Genesis,
        head: &Head,
        seed: &[EntityVersion],
        refs: &[RefChange],
    ) -> Result<()> {
        self.inner.create(genesis, head, seed, refs)
    }

    fn commit(
        &mut self,
        expected: &str,
        versions: &[EntityVersion],
        removals: &[EntityKey],
        refs: &[RefChange],
        record: &TransitionRecord,
        head: &Head,
    ) -> Result<CasOutcome> {
        self.inner
            .commit(expected, versions, removals, refs, record, head)
    }

    fn commit_hashed(
        &mut self,
        expected: &str,
        versions: &[EntityVersion],
        removals: &[EntityKey],
        refs: &[RefChange],
        record: &HashedTransition,
        head: &Head,
    ) -> Result<CasOutcome> {
        if self.last.is_none() {
            let previous = self.inner.head()?;
            let position = head.state_ref.position;
            assert!(self.inner.record(position)?.is_none());
            assert_eq!(
                self.inner.commit(
                    "different-parent",
                    versions,
                    removals,
                    refs,
                    record.record(),
                    head
                )?,
                CasOutcome::HeadMoved
            );
            assert_eq!(
                self.inner.commit_hashed(
                    "different-parent",
                    versions,
                    removals,
                    refs,
                    record,
                    head
                )?,
                CasOutcome::HeadMoved
            );
            let mut invalid = head.clone();
            invalid.last_record.push('x');
            let raw = self.inner.commit(
                expected,
                versions,
                removals,
                refs,
                record.record(),
                &invalid,
            );
            let hashed = self
                .inner
                .commit_hashed(expected, versions, removals, refs, record, &invalid);
            assert_eq!(raw.unwrap_err(), hashed.unwrap_err());
            assert_eq!(self.inner.head()?, previous);
            assert!(self.inner.record(position)?.is_none());
        }
        // Both paths start with the actual Store-produced record and otherwise identical inputs.
        let started = Instant::now();
        let outcome = if REUSE {
            self.inner
                .commit_hashed(expected, versions, removals, refs, record, head)?
        } else {
            self.inner
                .commit(expected, versions, removals, refs, record.record(), head)?
        };
        let apply_ns = started.elapsed().as_nanos();
        if outcome == CasOutcome::Applied {
            let published = self.inner.record_shared(head.state_ref.position)?.unwrap();
            assert_eq!(published.as_ref(), record.record());
            assert_eq!(record.hash(), head.last_record);
            assert_eq!(published.hash().unwrap(), record.hash());
            let same_record = std::ptr::eq(published.as_ref(), record.record());
            assert_eq!(same_record, REUSE);
            self.last = Some(Observation {
                apply_ns,
                same_record,
            });
        }
        Ok(outcome)
    }
}

impl<B, const REUSE: bool> Witness<B, REUSE> {
    fn new(inner: B) -> Self {
        Self { inner, last: None }
    }
}

fn request(action: &str) -> RequestedInvocation {
    let bindings = if action == "activate" {
        json!({"c":{"entity":"Child","id":"c0000"},"p":{"entity":"Parent","id":"p0000"}})
    } else {
        json!({"c":{"entity":"Child","id":"c0000"}})
    };
    let wire = json!({"format":"behavior.invocation.v1","capability":action,
                      "bindings":bindings,"input":{},"context":{}})
    .to_string();
    let (result, diagnostics) = RequestedInvocation::decode(&wire).unwrap();
    assert!(diagnostics.is_empty());
    result.unwrap()
}

fn step<B: Backend, const R: bool>(
    store: &mut Store<Witness<B, R>>,
    module: &Module,
    req: &RequestedInvocation,
) -> (Value, Observation) {
    let before = store.current_history().unwrap();
    let invocation = store
        .invoke(module, req, NOW, None, Some(&before.state_ref()))
        .unwrap();
    let bundle = invocation.bundle.unwrap();
    let committed = store
        .commit(module, &bundle.evaluated_state, &bundle)
        .unwrap();
    let after = store.current_history().unwrap();
    assert!(!committed.already);
    assert_eq!(committed.record_id, after.record);
    assert_eq!(committed.result_state, after.state_ref());
    let record = store.backend().record(after.position).unwrap().unwrap();
    let head = store.backend().head().unwrap().unwrap();
    let observed = json!({"reply": invocation.record.to_json_string(),
                          "diagnostics": invocation.record.diagnostics(),
                          "bundle": bundle, "record": record, "head": head,
                          "before": before.as_json(), "after": after.as_json()});
    (observed, store.backend().last.unwrap())
}

fn compare<B: Backend>(
    mut a: Store<Witness<B, false>>,
    mut b: Store<Witness<B, true>>,
    module: &Module,
    warmup: usize,
    samples: usize,
) -> Value {
    let calls = [request("finish"), request("activate")];
    let mut measurements = Vec::new();
    for index in 0..warmup + samples {
        let request = &calls[index % 2];
        let (old, new) = if index % 4 < 2 {
            (step(&mut a, module, request), step(&mut b, module, request))
        } else {
            let new = step(&mut b, module, request);
            (step(&mut a, module, request), new)
        };
        assert_eq!(old.0, new.0);
        let text = behavior_core::canonical::to_canonical_string(&old.0).unwrap();
        let row = json!({"index":index,"warmup":index < warmup,
                         "action": if index % 2 == 0 {"finish"} else {"activate"},
                         "raw_ns":old.1.apply_ns,"hashed_ns":new.1.apply_ns,
                         "raw_same_owner":old.1.same_record,"hashed_same_owner":new.1.same_record,
                         "exact_product_sha":behavior_core::canonical::tagged_hash("handoff-comparison",&old.0).unwrap(),
                         "product_bytes":text.len()});
        measurements.push(row);
    }
    let history = a.current_history().unwrap();
    assert_eq!(history, b.current_history().unwrap());
    json!({"measurements":measurements, "history":history.as_json(),
           "warmup":warmup, "samples":samples})
}

fn fixture(root: &Path) -> (Module, Genesis) {
    let initial = fs::read_to_string(root.join("creation.json")).unwrap();
    let doc = behavior_core::canonical::decode_strict(&initial).unwrap();
    let saved = fs::read_to_string(root.join("operation.json")).unwrap();
    let recovery = behavior_core::canonical::decode_strict(&saved).unwrap();
    let module = behavior_core::admit(recovery["provenance"]["program"].as_str().unwrap()).unwrap();
    let genesis = serde_json::from_value(doc["genesis"].clone()).unwrap();
    (module, genesis)
}

fn main() {
    let cwd = std::env::current_dir().unwrap();
    let mode = std::env::args().nth(1).unwrap();
    let dir = cwd.join("inputs");
    let (module, genesis) = fixture(&dir);
    let paths = [cwd.join("raw"), cwd.join("hashed")];
    match mode.as_str() {
        "memory" => {
            let a = Store::create(
                Witness::new(InMemoryBackend::new()),
                &module,
                genesis.clone(),
            )
            .unwrap();
            let b = Store::create(Witness::new(InMemoryBackend::new()), &module, genesis).unwrap();
            println!("{}", compare(a, b, &module, 8, 24));
        }
        "journal" => {
            for root in &paths {
                fs::DirBuilder::new().mode(0o700).create(root).unwrap();
            }
            let a = Store::create(
                Witness::new(JournalBackend::open(&paths[0]).unwrap()),
                &module,
                genesis.clone(),
            )
            .unwrap();
            let b = Store::create(
                Witness::new(JournalBackend::open(&paths[1]).unwrap()),
                &module,
                genesis,
            )
            .unwrap();
            let report = compare(a, b, &module, 0, 4);
            for position in 0..=4 {
                let name = format!("journal-{position:020}.json");
                let a = fs::read(paths[0].join(&name)).unwrap();
                let b = fs::read(paths[1].join(&name)).unwrap();
                assert_eq!(a, b);
                if position == 0 {
                    assert_eq!(a, fs::read(dir.join("creation.json")).unwrap());
                }
            }
            println!("{}", report);
        }
        "reopen" => {
            let a = Store::open(JournalBackend::open(&paths[0]).unwrap()).unwrap();
            let b = Store::open(JournalBackend::open(&paths[1]).unwrap()).unwrap();
            let left = a.current_history().unwrap();
            let right = b.current_history().unwrap();
            assert_eq!(left, right);
            assert_eq!(left.position, 4);
            for position in 1..=4 {
                assert_eq!(
                    a.backend().record(position).unwrap(),
                    b.backend().record(position).unwrap()
                );
            }
            println!("{}", json!({"history":left.as_json(),"exact_records":4}));
        }
        _ => panic!("unknown mode"),
    }
}
