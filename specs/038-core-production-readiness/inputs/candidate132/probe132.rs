use serde_json::{Value, json};
use std::hint::black_box;
use std::sync::Arc;
use std::time::Instant;

macro_rules! compare_suite {
    ($implementation:ident, $initial:expr, $variations:expr) => {{
        use $implementation::documents::{CommitBundle, probe132_candidate, probe132_memo};
        let initial: CommitBundle = serde_json::from_value($initial.clone()).unwrap();
        let initial_id = probe132_candidate(&initial).unwrap().hash().to_string();
        $variations.iter().map(|variation| {
            let bundle: CommitBundle = match serde_json::from_value(variation.clone()) {
                Ok(bundle) => bundle,
                Err(error) => return json!({"decode":error.to_string()}),
            };
            let observe = |observation| match observation {
                Ok(candidate) => {
                    let candidate: Arc<behavior_verify::governance::trusted::GovernanceCandidate> = candidate;
                    json!({"content":candidate.content(),"claim":candidate.as_json(),
                        "hash":candidate.hash(),"subject":candidate.subject(),"kind":candidate.kind()})
                }
                Err(error) => {
                    let error: $implementation::documents::StoreError = error;
                    json!({"display":error.to_string(),"debug":format!("{error:?}")})
                }
            };
            let cold = observe(probe132_candidate(&bundle));
            let (warm, same_entry, bundle_hash) = probe132_memo(|| {
                let first = probe132_candidate(&initial).unwrap();
                assert_eq!(first.hash(), initial_id);
                let found = probe132_candidate(&bundle);
                let same = found.as_ref().is_ok_and(|found| Arc::ptr_eq(&first, found));
                let warm = observe(found);
                let hash = match bundle.hash() {
                    Ok(hash) => json!({"hash":hash}),
                    Err(error) => json!({"display":error.to_string(),"debug":format!("{error:?}")}),
                };
                (warm, same, hash)
            });
            assert_eq!(cold, warm);
            json!({"candidate":warm,"memo_hit":same_entry,"bundle_hash":bundle_hash})
        }).collect::<Vec<_>>()
    }};
}

fn cases(original: &Value) -> Vec<Value> {
    let mut cases = vec![original.clone()];
    for key in original.as_object().unwrap().keys() {
        let mut missing = original.clone();
        missing.as_object_mut().unwrap().remove(key);
        cases.push(missing);
        for value in [json!(false), json!(17), json!("different"), json!(null), json!([]), json!({})] {
            let mut mutated = original.clone();
            mutated[key] = value;
            cases.push(mutated);
        }
    }
    for key in original["record"].as_object().unwrap().keys() {
        let mut missing = original.clone();
        missing["record"].as_object_mut().unwrap().remove(key);
        cases.push(missing);
    }
    for depth in [1, 64, 125, 129] {
        let mut mutated = original.clone();
        mutated["record"]["unknown"] = (0..depth).fold(json!(true), |v, _| json!([v]));
        cases.push(mutated);
    }
    for value in [json!(u64::MAX), json!(i64::MIN), json!(0.0), json!(-0.0), json!(["☃","a\0b","a\\b", "雪"]),
                  json!({"b":1,"a":2}), json!([true,true])] {
        let mut changed = original.clone();
        changed["record"]["unknown"] = value.clone();
        cases.push(changed);
        let mut changed = original.clone();
        changed["read_facts"] = value;
        cases.push(changed);
    }
    let different_hash = format!("sha256:{}", "a".repeat(64));
    let mut changed = original.clone();
    changed["evaluated_history"]["record"] = json!(different_hash);
    cases.push(changed);
    let mut changed = original.clone();
    changed["transition_hash"] = json!(different_hash);
    cases.push(changed);
    let mut changed = original.clone();
    changed["commit_time"] = json!("2026-10-19T13:02:01Z");
    cases.push(changed);
    let mut changed = original.clone();
    changed["authorization_context"] = json!({"invalid_context":true});
    cases.push(changed);
    cases
}

fn native_projection(original: &Value) -> Value {
    let variants = cases(original);
    let a = compare_suite!(original_store, original, variants);
    let b = compare_suite!(changed_store, original, variants);
    assert_eq!(a, b);
    assert_eq!(a[0]["memo_hit"], true);
    let hits=a.iter().filter(|row| row["memo_hit"]==true).count();
    let valid=a.iter().filter(|row| row["candidate"].get("claim").is_some()).count();
    assert!(hits>1 && valid>hits && a.len()>valid);
    json!({"rows":a.len(),"validated_candidates":valid,"memo_hits":hits,"complete_observations_equal":true})
}

macro_rules! timed {
    ($implementation:ident, $bundle:expr, $warm:expr, $repeat:expr) => {{
        use $implementation::documents::{probe132_candidate, probe132_memo};
        let run = || {
            let start=Instant::now();
            for _ in 0..$repeat {
                black_box(probe132_candidate(black_box(&$bundle)).unwrap());
            }
            start.elapsed().as_nanos() / $repeat
        };
        if $warm {
            probe132_memo(|| {
                black_box(probe132_candidate(&$bundle).unwrap());
                run()
            })
        } else {
            run()
        }
    }};
}

fn timing(original: &Value) -> Value {
    let a: original_store::documents::CommitBundle = serde_json::from_value(original.clone()).unwrap();
    let b: changed_store::documents::CommitBundle = serde_json::from_value(original.clone()).unwrap();
    const WARM_REPEAT:u128=48;
    const COLD_REPEAT:u128=8;
    let mut old_warm=Vec::new();
    let mut new_warm=Vec::new();
    let mut old_cold=Vec::new();
    let mut new_cold=Vec::new();
    for round in 0..7 {
        let mut left = || {
            old_warm.push(timed!(original_store, a, true, WARM_REPEAT));
            old_cold.push(timed!(original_store, a, false, COLD_REPEAT));
        };
        let mut right = || {
            new_warm.push(timed!(changed_store, b, true, WARM_REPEAT));
            new_cold.push(timed!(changed_store, b, false, COLD_REPEAT));
        };
        if round%2==0 { left(); right(); } else { right(); left(); }
    }
    let median = |times: &mut Vec<u128>| { times.sort_unstable(); times[3] };
    json!({"old_warm_ns":median(&mut old_warm), "new_warm_ns":median(&mut new_warm),
           "old_cold_ns":median(&mut old_cold), "new_cold_ns":median(&mut new_cold),
           "rounds":7, "warm_iterations":WARM_REPEAT, "cold_iterations":COLD_REPEAT,
           "decision_record_bytes":original["record"].to_string().len(),
           "read_facts_bytes":original["read_facts"].to_string().len()})
}

fn main() {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    assert_eq!(args.len(), 2);
    for filename in args {
        let text=std::fs::read_to_string(filename).unwrap();
        let recovery=behavior_core::canonical::decode_strict(&text).unwrap();
        let document=&recovery["bundle"];
        let cases=native_projection(document);
        let profile=timing(document);
        println!("{}",json!({"comparison":cases,"timing":profile}));
    }
}
