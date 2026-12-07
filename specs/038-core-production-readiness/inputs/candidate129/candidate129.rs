use candidate::governance::trusted::GovernanceCandidate as Candidate;
use behavior_verify::governance::trusted::GovernanceCandidate as Original;
use behavior_store::{documents::CommitBundle, StoreError};
use serde_json::{Value, json};
use std::hint::black_box;
use std::time::Instant;

#[allow(dead_code)]
mod original_fixtures {
    include!("candidate_probe079.rs");

    pub fn content() -> [Value; 2] {
        [action()["content"].clone(), migration()["content"].clone()]
    }
}

fn original(content: &Value) -> Result<Original, String> {
    let identity = behavior_store::documents::hash_of(
        behavior_verify::hashing::TAG_CANDIDATE_TRANSITION_V2,
        content,
    ).map_err(|error| match error {
        StoreError::BundleInvalid(message) => message,
        other => panic!("unexpected initial hash error {other:?}"),
    })?;
    Original::from_value(json!({
        "format": "behavior.governance_candidate.v2",
        "content": content,
        "transition_hash": identity,
    })).map_err(|error| error.to_string())
}

macro_rules! projection {
    ($value:expr) => {{
        let value = $value;
        json!({"json":value.as_json(),"id":value.hash(),"kind":value.kind(),
               "content":value.content(),"subject":value.subject()})
    }}
}

fn compare(value: &Value) -> bool {
    let expected = original(value).map(|v| projection!(v));
    let observed = Candidate::from_transition_content(value).map(|v| projection!(v));
    assert_eq!(observed, expected);
    observed.is_ok()
}

fn compare_external(value: Value) -> bool {
    let expected = Original::from_value(value.clone())
        .map(|v| projection!(v))
        .map_err(|e| (e.code, e.message));
    let actual = Candidate::from_value(value)
        .map(|v| projection!(v))
        .map_err(|e| (e.code, e.message));
    assert_eq!(actual, expected);
    actual.is_ok()
}

fn nested(depth: usize) -> Value {
    (0..depth).fold(json!(true), |v, _| Value::Array(vec![v]))
}

fn transit_cases(good: &Value) -> (usize, usize, usize) {
    assert!(compare(good));
    let mut cases = vec![good.clone(), json!(null), json!([]), json!("text"), json!(12)];
    for field in good.as_object().unwrap().keys() {
        let mut missing = good.clone();
        missing.as_object_mut().unwrap().remove(field);
        cases.push(missing);
        for bad in [json!(false), json!(1), json!(null), json!("bad"), json!({}), json!([])] {
            let mut value = good.clone();
            value[field] = bad;
            cases.push(value);
        }
    }
    for depth in [0, 62, 63, 64, 65, 123, 124, 125, 126, 127, 128, 140] {
        let mut value = good.clone();
        value["no_such_field"] = nested(depth);
        cases.push(value);
    }
    for field in ["hash", "kind", "read_set"] {
        let mut value = good.clone();
        value[field] = json!({"léaf":[u64::MAX, 1.5, i64::MIN]});
        cases.push(value);
    }
    let successful = cases.iter().filter(|value| compare(value)).count();
    let claim = original(good).unwrap().as_json();
    let sequence = json!([claim["format"],claim["transition_hash"],claim["content"]]);
    let mut stale = claim.clone();
    stale["transition_hash"] = json!(format!("sha256:{}", "ab".repeat(32)));
    assert!(compare_external(claim));
    assert!(compare_external(sequence));
    assert!(!compare_external(stale));
    (cases.len(), successful, 3)
}

fn captured_content(path: &std::ffi::OsStr) -> Value {
    let data = std::fs::read_to_string(path).unwrap();
    let entry = behavior_core::canonical::decode_strict(&data).unwrap();
    let bundle: CommitBundle = serde_json::from_value(entry["bundle"].clone()).unwrap();
    let candidate = bundle.governance_candidate().unwrap();
    assert_eq!(candidate.hash(), bundle.transition_hash);
    candidate.content().clone()
}

const ROUNDS: usize = 7;
const ITERATIONS: u128 = 24;
fn time(mut call: impl FnMut()) -> u128 {
    let started = Instant::now();
    for _ in 0..ITERATIONS {
        call();
    }
    started.elapsed().as_nanos() / ITERATIONS
}

fn measure(value: &Value) -> (u128, u128) {
    let old = || { black_box(original(black_box(value)).unwrap()); };
    let new = || { black_box(Candidate::from_transition_content(black_box(value)).unwrap()); };
    old();
    new();
    let (mut original, mut reused) = ([0; ROUNDS], [0; ROUNDS]);
    for index in 0..ROUNDS {
        if index % 2 == 0 {
            original[index] = time(old);
            reused[index] = time(new);
        } else {
            reused[index] = time(new);
            original[index] = time(old);
        }
    }
    original.sort_unstable();
    reused.sort_unstable();
    (original[ROUNDS / 2], reused[ROUNDS / 2])
}

fn main() {
    let paths: Vec<_> = std::env::args_os().skip(1).collect();
    assert_eq!(paths.len(), 2);
    let native: Vec<_> = paths.iter().map(|p| captured_content(p)).collect();
    let [action, migration] = original_fixtures::content();
    let mut totals = (0, 0, 0);
    for seed in [&action, &migration].into_iter().chain(native.iter()) {
        let (cases, good, checked_claims) = transit_cases(seed);
        totals.0 += cases;
        totals.1 += good;
        totals.2 += checked_claims;
    }
    for (index, value) in native.iter().enumerate() {
        let (old, new) = measure(value);
        println!("{}", json!({"sample":index, "content_bytes":value.to_string().len(),
            "old_median_ns":old,"reuse_median_ns":new,"rounds":ROUNDS,"iterations":ITERATIONS}));
    }
    println!("{}",json!({"construction_rows":totals.0,"accepted":totals.1,
        "external_claim_rows":totals.2,"same_exact_observations":true}));
}
