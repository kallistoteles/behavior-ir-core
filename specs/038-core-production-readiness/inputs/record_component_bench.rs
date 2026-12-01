#[path = "record_component_subject.rs"]
mod subject;

use behavior_engine::store::{Backend, journal::JournalBackend};
use std::{collections::BTreeMap, hint::black_box, path::Path, time::Instant};

fn measure(mut operation: impl FnMut(), warmup: usize, samples: usize) -> Vec<u64> {
    for _ in 0..warmup {
        operation();
    }
    (0..samples)
        .map(|_| {
            let started = Instant::now();
            operation();
            started.elapsed().as_nanos().try_into().unwrap()
        })
        .collect()
}

fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    assert_eq!(args.len(), 6);
    let bytes = std::fs::read(&args[0]).unwrap();
    let position: u64 = args[2].parse().unwrap();
    let record = subject::decode_fixture(&bytes, position, &args[3]).unwrap();
    let warmup: usize = args[4].parse().unwrap();
    let samples: usize = args[5].parse().unwrap();
    let equal_record = record.clone();
    assert_eq!(record, equal_record);
    let mut different_record = record.clone();
    different_record.position += 1;
    assert_ne!(record, different_record);
    let backend = JournalBackend::open(Path::new(&args[1])).unwrap();
    assert_eq!(backend.record(position).unwrap().as_ref(), Some(&record));
    assert!(backend.record(0).unwrap().is_none());
    assert!(backend.record(position + 1).unwrap().is_none());
    assert_eq!(backend.head().unwrap().unwrap().last_record, args[3]);

    let mut durations = BTreeMap::new();
    durations.insert(
        "clone_drop",
        measure(
            || drop(black_box(black_box(&record).clone())),
            warmup,
            samples,
        ),
    );
    durations.insert(
        "full_equal",
        measure(
            || {
                assert!(black_box(&record) == black_box(&equal_record));
            },
            warmup,
            samples,
        ),
    );
    durations.insert(
        "to_value_drop",
        measure(
            || drop(black_box(serde_json::to_value(black_box(&record)).unwrap())),
            warmup,
            samples,
        ),
    );
    durations.insert(
        "record_hash_drop",
        measure(
            || drop(black_box(black_box(&record).hash().unwrap())),
            warmup,
            samples,
        ),
    );
    durations.insert(
        "decode_entry_drop",
        measure(
            || drop(black_box(subject::decode_entry(black_box(&bytes)).unwrap())),
            warmup,
            samples,
        ),
    );
    durations.insert(
        "journal_record_drop",
        measure(
            || {
                drop(black_box(
                    backend.record(black_box(position)).unwrap().unwrap(),
                ))
            },
            warmup,
            samples,
        ),
    );
    durations.insert(
        "journal_head_drop",
        measure(
            || drop(black_box(backend.head().unwrap().unwrap())),
            warmup,
            samples,
        ),
    );
    println!(
        "{}",
        serde_json::json!({
            "operations": ["clone_drop", "full_equal", "to_value_drop", "record_hash_drop", "decode_entry_drop", "journal_record_drop", "journal_head_drop"],
            "warmup": warmup,
            "samples": samples,
            "durations_ns": durations,
            "checks": {"exact_clone": true, "exact_journal_record": true, "altered_record_unequal": true}
        })
    );
}
