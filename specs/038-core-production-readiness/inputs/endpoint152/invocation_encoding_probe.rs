use serde_json::{Value as Json, json};
use std::hint::black_box;
use std::time::Instant;

mod canonical;
mod before;
mod after;

fn unsealed(mut record: Json) -> Json {
    record.as_object_mut().unwrap().remove("record_id");
    record
}

fn verify_case(input: &Json, inner: &str, archived: Option<&str>) {
    let a = before::finish_evaluated_record(input.clone(), inner);
    let b = after::finish_evaluated_record(input.clone(), inner);
    match (a, b) {
        (Ok(a), Ok(b)) => {
            let previous = a.to_json_string();
            assert_eq!(b.to_json_string(), previous, "baseline/staged encoded bytes differ");
            assert_eq!(b.to_json_string(), b.as_json().to_string(), "staged value bytes differ");
            assert_eq!(a.record_id(), b.record_id(), "baseline/staged identity differs");
            assert_eq!(a.as_json(), b.as_json());
            assert_eq!(format!("{a:?}"), format!("{b:?}"));
            assert_eq!(b.clone().to_json_string(), previous);
            if let Some(archived) = archived {
                assert_eq!(previous, archived, "old/staged route differs from retained original");
            }
            let metadata = json!({"quote":"résumé \n \" \\","record_id":7,"data":[null, true]});
            let a = before::with_intent_metadata(a, Some(metadata.clone())).unwrap();
            let b = after::with_intent_metadata(b, Some(metadata)).unwrap();
            assert_eq!(b.to_json_string(), a.to_json_string(), "metadata bytes differ");
            assert_eq!(b.to_json_string(), b.as_json().to_string(), "stale retained bytes after metadata");
            assert_eq!(a.record_id(), b.record_id(), "metadata identity differs");
        }
        (Err(a), Err(b)) => assert_eq!(a.to_string(), b.to_string(), "first encoding error differs"),
        _ => panic!("baseline/staged result differs"),
    }
}

fn ns(start: Instant) -> u64 {
    start.elapsed().as_nanos().try_into().unwrap()
}

fn prior(input: &Json, inner: &str) -> (u64, u64) {
    let owned = input.clone();
    let t = Instant::now();
    let record = before::finish_evaluated_record(black_box(owned), black_box(inner)).unwrap();
    let construction = ns(t);
    let t = Instant::now();
    let support = black_box(record.to_json_string());
    let reply = black_box(record.to_json_string());
    let outputs = ns(t);
    // Keep both results live, as on the original support and delivery path.
    black_box((support, reply));
    (construction, outputs)
}

fn candidate(input: &Json, inner: &str) -> (u64, u64) {
    let owned = input.clone();
    let t = Instant::now();
    let record = after::finish_evaluated_record(black_box(owned), black_box(inner)).unwrap();
    let construction = ns(t);
    let t = Instant::now();
    let support = black_box(record.to_json_string());
    let reply = black_box(record.to_json_string());
    let outputs = ns(t);
    black_box((support, reply));
    (construction, outputs)
}

fn measure(label: &str, input: &Json, inner: &str) -> Json {
    for _ in 0..8 {
        prior(input, inner);
        candidate(input, inner);
    }
    let mut baseline = Vec::new();
    let mut modified = Vec::new();
    for i in 0..101 {
        if i % 2 == 0 {
            baseline.push(prior(input, inner));
            modified.push(candidate(input, inner));
        } else {
            modified.push(candidate(input, inner));
            baseline.push(prior(input, inner));
        }
    }
    json!({"label":label,"inner_bytes":inner.len(),"pairs":101,
           "columns":["construction_with_hash_ns","two_original_exports_ns"],
           "baseline_ns":baseline, "candidate_ns":modified})
}

fn main() {
    let args = std::env::args().collect::<Vec<_>>();
    let mut comparisons = 0;
    let mut measurements = Vec::new();
    for (label, file) in ["finish", "activate"].into_iter().zip(&args[1..3]) {
        let support = std::fs::read_to_string(file).unwrap();
        let support = canonical::decode_strict(&support).unwrap();
        let response = support["observation"].as_str().unwrap();
        let envelope = unsealed(canonical::decode_strict(response).unwrap());
        let inner = canonical::to_canonical_string(&envelope["outcome"]["record"]).unwrap();
        assert_eq!(inner, canonical::to_canonical_string(&support["bundle"]["record"]).unwrap());
        verify_case(&envelope, &inner, Some(response));
        comparisons += 1;
        if args.get(3).is_none() {
            measurements.push(measure(label, &envelope, &inner));
        }
    }
    // Exercise field positions in the actual serde map, embedded record_id
    // names, ASCII escapes and Unicode, and independent fallback errors.
    for i in 0..64 {
        for kind in ["decision", "read"] {
            let inner = json!({"kind":kind,"value":[i, "日\n\t\"", null],"record_id":"inner:unchanged"});
            let text = canonical::to_canonical_string(&inner).unwrap();
            let root = json!({"a":i,"outcome":{"kind":"evaluated","record_kind":kind,"record":inner},
                "x":{"record_id":"argument","tag":"\u{0001}","i":i}, "z":[false]});
            verify_case(&root, &text, None);
            comparisons += 1;
            let mut bad = root.clone();
            bad["a"] = json!(1.25);
            verify_case(&bad, &text, None);
            comparisons += 1;
        }
    }
    println!("{}", json!({"compared_cases":comparisons,"measurements":measurements}));
}
