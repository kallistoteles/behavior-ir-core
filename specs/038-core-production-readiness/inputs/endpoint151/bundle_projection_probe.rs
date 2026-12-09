use serde_json::{Value as Json, json};
use sha2::{Digest, Sha256};
use std::hint::black_box;
use std::time::Instant;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TrustedError {
    pub code: &'static str,
    pub message: String,
}
type R<T> = Result<T, TrustedError>;

mod hashing;
mod before;
mod after;

fn prior(value: &Json) -> R<()> {
    before::ValidatedBundleEvidence::from_json(value)?.into_facts().map(drop)
}

fn candidate(value: &Json) -> R<()> {
    after::validate(value)
}

fn compare(value: &Json, cases: &mut usize) {
    assert_eq!(prior(value), candidate(value), "evidence projection differs");
    *cases += 1;
}

fn evidence(size: usize) -> Json {
    let ids = (0..size).map(|i| format!("id{i:05}")).collect::<Vec<_>>();
    let members = ids.iter().map(|id| json!({"id": id})).collect::<Vec<_>>();
    let hash = hashing::document_hash(hashing::TAG_QUERY_RESULT, &json!(members)).unwrap();
    json!({
        "existence": ids.iter().map(|id| json!({"entity":"E","id":id,"exists":true})).collect::<Vec<_>>(),
        "identities": ids.iter().map(|id| json!({"entity":"E","id":id,"used":true})).collect::<Vec<_>>(),
        "references": [{"entity":"E","id":"target","incoming":
            ids.iter().map(|id|json!({"entity":"E","id":id,"field":"target"})).collect::<Vec<_>>() }],
        "queries": [{"instance":"query-1","definition":"definition","entity":"E","captures":[],
                     "members":members,"result_hash":hash}],
        "fields": ids.iter().map(|id| json!({"entity":"E","id":id,"field":"value","value":null})).collect::<Vec<_>>(),
    })
}

fn elapsed(
    f: impl Fn(&Json) -> R<()>,
    value: &Json,
) -> u64 {
    let start = Instant::now();
    black_box(f(black_box(value))).unwrap();
    start.elapsed().as_nanos().try_into().unwrap()
}

fn measure(label: &str, value: &Json, count: usize) -> Json {
    for _ in 0..8 {
        elapsed(prior, value);
        elapsed(candidate, value);
    }
    let mut baseline = Vec::new();
    let mut modified = Vec::new();
    for i in 0..count {
        if i % 2 == 0 {
            baseline.push(elapsed(prior, value));
            modified.push(elapsed(candidate, value));
        } else {
            modified.push(elapsed(candidate, value));
            baseline.push(elapsed(prior, value));
        }
    }
    json!({"label":label,"input_bytes":value.to_string().len(),"pairs":count,
           "baseline_ns":baseline, "candidate_ns":modified})
}

fn main() {
    let args = std::env::args().collect::<Vec<_>>();
    let pkg = std::fs::read(&args[1]).unwrap();
    let manifest = std::fs::read_to_string(&args[2]).unwrap();
    let manifest = behavior_core::canonical::decode_strict(&manifest).unwrap();
    assert_eq!(manifest["package_digest"], format!("sha256:{:x}", Sha256::digest(&pkg)));
    let pkg = behavior_core::canonical::decode_strict(std::str::from_utf8(&pkg).unwrap()).unwrap();
    let originals = pkg["cases"].as_array().unwrap();
    assert_eq!(manifest["case_count"], originals.len());
    let mut compared = 0;
    for case in originals {
        let facts = &case["candidate"]["content"]["read_facts"];
        let old = before::ValidatedBundleEvidence::from_json(facts).unwrap().into_facts().unwrap();
        assert_eq!(old.to_json(), case["expected_facts"]);
        compare(facts, &mut compared);
        let mut malformed = facts.clone();
        malformed["universe"] = json!([]);
        compare(&malformed, &mut compared);
        for section in ["existence", "identities", "references", "queries", "fields"] {
            let Some(items) = facts[section].as_array() else { continue };
            if items.is_empty() { continue; }
            let mut mutated = facts.clone();
            mutated[section].as_array_mut().unwrap().push(items[0].clone());
            compare(&mutated, &mut compared);
            mutated[section][0]["unexpected"] = json!(null);
            compare(&mutated, &mut compared);
        }
    }
    let valid = evidence(3);
    validate_malformed(&valid, &mut compared);
    let largest = originals.iter().map(|c| &c["candidate"]["content"]["read_facts"])
        .max_by_key(|v| v.to_string().len()).unwrap();
    let read_support = |input: &str| {
        let support = std::fs::read_to_string(input).unwrap();
        behavior_core::canonical::decode_strict(&support).unwrap()["bundle"]["read_facts"].clone()
    };
    let finish = read_support(&args[3]);
    let activate = read_support(&args[4]);
    compare(&finish, &mut compared);
    compare(&activate, &mut compared);
    assert_eq!(finish["existence"].as_array().unwrap().len(), 128);
    assert_eq!(activate["existence"].as_array().unwrap().len(), 127);
    let measurements = if args.get(5).is_some_and(|arg| arg == "--compare-only") {
        Vec::new()
    } else {
        vec![
            measure("retained finish support", &finish, 101),
            measure("retained activate support", &activate, 101),
            measure("largest retained producer case", largest, 101),
            measure("generated 2", &evidence(2), 101),
            measure("generated 256", &evidence(256), 101),
            measure("generated 4096", &evidence(4096), 33),
        ]
    };
    println!("{}", json!({"producer_cases":originals.len(),"compared_outcomes":compared,
                           "measurements":measurements}));
}

fn validate_malformed(valid: &Json, compared: &mut usize) {
    compare(valid, compared);
    for section in ["existence", "identities", "references", "queries", "fields"] {
        let mut malformed = valid.clone();
        let first = malformed[section][0].clone();
        malformed[section].as_array_mut().unwrap().insert(0, first);
        assert!(prior(&malformed).is_err());
        compare(&malformed, compared);
        let mut malformed = valid.clone();
        malformed[section] = json!(null);
        compare(&malformed, compared);
    }
    for key in ["value", "field", "id", "entity"] {
        let mut malformed = valid.clone();
        malformed["fields"][0].as_object_mut().unwrap().remove(key);
        compare(&malformed, compared);
    }
    let mut malformed = valid.clone();
    malformed["queries"][0]["result_hash"] = json!(format!("sha256:{}", "0".repeat(64)));
    compare(&malformed, compared);
    let mut malformed = valid.clone();
    malformed["queries"][0]["captures"] = json!([{"read":"x"}]);
    compare(&malformed, compared);
}
