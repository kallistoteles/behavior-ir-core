use behavior_core::eval::prepared::PreparedSnapshot;
use behavior_core::facts::Facts;
use behavior_core::invocation::InvocationRecord;
use behavior_core::record::{DecisionRecord, reproduce_prepared_value};
use serde_json::{Value, json};
use std::hint::black_box;
use std::path::Path;
use std::time::Instant;

const ROUNDS: usize = 7;
const ITERATIONS: usize = 8;

fn format_ns(value: u128) -> u64 {
    u64::try_from(value).unwrap()
}

fn run(name: &str) -> Value {
    let source = std::fs::read_to_string(Path::new("inputs").join(name)).unwrap();
    let recovery = behavior_core::canonical::decode_strict(&source).unwrap();
    let program = recovery["provenance"]["program"].as_str().unwrap();
    let module = behavior_core::admit(program).unwrap();
    let saved = recovery["observation"].as_str().unwrap();
    let original = InvocationRecord::from_replay(&module, saved).unwrap();
    assert_eq!(original.to_json_string(), saved);
    assert_eq!(
        original.diagnostics(),
        &recovery["provenance"]["diagnostics"]
    );
    assert_eq!(behavior_core::serialize::to_wire_json(&module), program);
    let envelope = original.as_json();
    let inner = &envelope["outcome"]["record"];
    let inner_text = inner.to_string();
    let facts = Facts::from_json(&inner["facts"]).unwrap();
    let parent = PreparedSnapshot::new(&module, &facts).unwrap().unwrap();
    let request = json!({"data_version":envelope["data_version"],"action":envelope["capability"],
                         "state":inner["state"],"input":envelope["input"],"context":envelope["context"]});
    let retained = parent.evaluate(&module, &request.to_string(), &facts);
    assert_eq!(retained.record().as_json(), inner);
    let names = [
        "module_wire_encode",
        "decision_text_encode",
        "decision_strict_value_decode",
        "decision_closed_decode",
        "decision_with_retained_hint",
        "invocation_encode",
        "invocation_with_retained_hint",
        "invocation_replay",
    ];
    let mut samples = vec![vec![]; names.len()];
    for round in 0..ROUNDS {
        for offset in 0..names.len() {
            let index = (round + offset) % names.len();
            let t = Instant::now();
            for _ in 0..ITERATIONS {
                match index {
                    0 => {
                        let value = behavior_core::serialize::to_wire_json(black_box(&module));
                        assert_eq!(black_box(value).as_str(), program);
                    }
                    1 => {
                        assert_eq!(black_box(inner).to_string(), inner_text);
                    }
                    2 => {
                        let value = behavior_core::canonical::decode_strict(black_box(&inner_text))
                            .unwrap();
                        assert_eq!(&value, inner);
                    }
                    3 => {
                        let value = DecisionRecord::from_json(black_box(&inner_text)).unwrap();
                        assert_eq!(value.as_json(), inner);
                    }
                    4 => {
                        let value = reproduce_prepared_value(
                            black_box(&module),
                            black_box(inner),
                            black_box(&facts),
                            black_box(&parent),
                            Some(black_box(&retained)),
                        )
                        .unwrap();
                        assert_eq!(value.record().as_json(), inner);
                    }
                    5 => {
                        assert_eq!(black_box(&original).to_json_string(), saved);
                    }
                    6 => {
                        assert!(
                            black_box(&original)
                                .check_retained_recovery(
                                    black_box(&module),
                                    black_box(&parent),
                                    black_box(&retained)
                                )
                                .unwrap()
                        );
                    }
                    7 => {
                        let value =
                            InvocationRecord::from_replay(black_box(&module), black_box(saved))
                                .unwrap();
                        assert_eq!(value.to_json_string(), saved);
                        assert_eq!(value.diagnostics(), original.diagnostics());
                    }
                    _ => unreachable!(),
                }
            }
            samples[index]
                .push(format_ns(t.elapsed().as_nanos()) / u64::try_from(ITERATIONS).unwrap());
        }
    }
    let measurements: Vec<_> = names
        .into_iter()
        .zip(samples)
        .map(|(name, rows)| {
            let mut sorted = rows.clone();
            sorted.sort_unstable();
            json!({"phase":name,"samples_ns":rows,"median_ns":sorted[ROUNDS/2]})
        })
        .collect();
    json!({"source":name,"action":envelope["capability"],"program_bytes":program.len(),
           "decision_bytes":inner_text.len(),"observation_bytes":saved.len(),
           "rounds":ROUNDS,"iterations":ITERATIONS,"measurements":measurements})
}

fn main() {
    println!("{}", json!([run("finish.json"), run("activate.json")]));
}
