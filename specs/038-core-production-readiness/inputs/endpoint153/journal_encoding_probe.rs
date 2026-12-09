extern crate self as behavior_core;
pub mod canonical;
mod fast;
use behavior_store::documents::{Head, TransitionRecord};
use serde::Serialize;
use serde_json::{Value as Json, json};
use std::hint::black_box;
use std::time::Instant;

fn prior(record: &TransitionRecord, head: &Head) -> Result<(String, String), String> {
    let hash = behavior_store::documents::hash_of(&record.format, record).map_err(|e| e.to_string())?;
    let text = prior_text(record, head)?;
    Ok((hash, text))
}

fn prior_text(record: &TransitionRecord, head: &Head) -> Result<String, String> {
    let entry = fast::Entry::Transition { record, head: head.clone() };
    let value = serde_json::to_value(&entry).map_err(|e| e.to_string())?;
    let text = original_core::canonical::to_canonical_string(&value).map_err(|e| e.to_string())?;
    original_core::canonical::strict_value(value).map_err(|e| e.to_string())?;
    Ok(text)
}

fn candidate(record: &TransitionRecord, head: &Head) -> Result<(String, String, bool), String> {
    let (hash, retained) = fast::hash_with_bytes(record).map_err(|e| e.to_string())?;
    if let Some(record_text) = retained
        && let Some(text) = fast::transition_text(&record_text, head).map_err(|e| e.0)?
    {
        return Ok((hash, text, true));
    }
    prior_text(record, head).map(|text| (hash, text, false))
}

fn check(record: &TransitionRecord, head: &Head, archive: Option<&str>, retained: Option<bool>) {
    let expected = prior(record, head);
    let used = candidate(record, head);
    let projected = used.as_ref().map(|(hash,text,_)| (hash.clone(),text.clone()))
        .map_err(|error| error.clone());
    if expected != projected {
        panic!("journal comparison differs");
    }
    if let Ok((hash, text, got_retained)) = used {
        if let Some(expected_retained) = retained {
            assert_eq!(got_retained, expected_retained, "journal eligibility differs");
        }
        if let Some(archive) = archive {
            assert!(text == archive, "journal bytes differ from archive");
            assert_eq!(hash, head.last_record, "event identity differs from archive");
        }
    }
}

fn probe(record: &TransitionRecord, head: &Head, staged: bool) -> (u64, u64) {
    let start = Instant::now();
    if staged {
        let (hash, text) = black_box(fast::hash_with_bytes(black_box(record)).unwrap());
        let hash_ns = ns(start);
        let start = Instant::now();
        black_box(fast::transition_text(text.as_deref().unwrap(), black_box(head)).unwrap());
        black_box(hash);
        (hash_ns, ns(start))
    } else {
        let hash = black_box(behavior_store::documents::hash_of(&record.format, black_box(record)).unwrap());
        let hash_ns = ns(start);
        let start = Instant::now();
        black_box(prior_text(record, black_box(head)).unwrap());
        black_box(hash);
        (hash_ns, ns(start))
    }
}

fn ns(start: Instant) -> u64 {
    start.elapsed().as_nanos().try_into().unwrap()
}

fn run(name: &str, file: &str, timing: bool) -> (Json, usize) {
    let archived = std::fs::read_to_string(file).unwrap();
    let value = canonical::decode_strict(&archived).unwrap();
    let record: TransitionRecord = serde_json::from_value(value["record"].clone()).unwrap();
    let head: Head = serde_json::from_value(value["head"].clone()).unwrap();
    check(&record, &head, Some(&archived), Some(true));
    let mut cases = 1;
    for (depth, expected) in [(0,true),(60,true),(66,false),(120,false),(134,false)] {
        let mut sample = record.clone();
        let data = (0..depth).fold(json!("雪\"\n"), |v,_| json!([v]));
        sample.bundle.as_mut().unwrap().authorization_context = Some(data);
        check(&sample, &head, None, Some(expected));
        cases += 1;
    }
    for i in 0..32_u64 {
        let mut sample = record.clone();
        sample.bundle.as_mut().unwrap().authorization_context = Some(
            json!({"input": [null, i, i64::MIN, u64::MAX, false], "record_id":"deep"})
        );
        let mut trial_head = head.clone();
        trial_head.last_record.push_str("\n\"\\雪");
        if i % 2 == 0 {
            trial_head.schema = Some(behavior_store::documents::SchemaRef{
                hash: hex_tag(i),
                declarations: std::collections::BTreeMap::from([("A".into(),"Ω\n\"".into())]),
                since: i,
                migration_record: hex_tag(i+1),
            });
        }
        check(&sample, &trial_head, None, Some(true));
        cases += 1;
    }
    let mut changed = record.clone();
    changed.bundle.as_mut().unwrap().authorization_context = Some(json!({"f":1.25}));
    assert!(prior(&changed,&head).is_err());
    check(&changed,&head,None,None);
    cases += 1;
    if !timing {
        return (Json::Null, cases);
    }
    let mut baseline = Vec::new();
    let mut staged = Vec::new();
    for _ in 0..8 {
        probe(&record, &head, false);
        probe(&record, &head, true);
    }
    for i in 0..101 {
        if i % 2 == 0 {
            baseline.push(probe(&record, &head, false));
            staged.push(probe(&record, &head, true));
        } else {
            staged.push(probe(&record, &head, true));
            baseline.push(probe(&record, &head, false));
        }
    }
    (json!({
        "label":name, "entry_bytes":archived.len(), "pairs":101,
        "columns":["hash_encoding_ns","journal_encoding_and_reader_guard_ns"],
        "baseline_ns":baseline, "candidate_ns":staged
    }), cases)
}

fn hex_tag(value: u64) -> String {
    format!("sha256:{value:064x}")
}

fn main() {
    let arg = std::env::args().collect::<Vec<_>>();
    let timing = arg.get(3).is_none();
    let (a, cases_a) = run("finish", &arg[1], timing);
    let (b, cases_b) = run("activate", &arg[2], timing);
    println!("{}", json!({"compared_cases":cases_a+cases_b,"measurements":[a,b]}));
}
