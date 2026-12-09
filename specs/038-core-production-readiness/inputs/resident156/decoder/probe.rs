// Inputs are exact DecisionRecord bodies extracted from audited durable events.
use behavior_core::DecisionRecord;
use serde_json::{Value,json};
use std::hint::black_box;
use std::time::Instant;

fn outcome(value: Value) -> Value {
    match DecisionRecord::from_value(value) {
        Ok(record) => json!({"accepted":true,"record":record.as_json()}),
        Err(error) => json!({"accepted":false,"error":error.to_string()}),
    }
}

fn main() {
    let path=std::env::args().nth(1).unwrap();
    let raw:Value=serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap();
    let expected=outcome(raw.clone());
    assert_eq!(expected["accepted"],true);
    let mut cases=Vec::new();
    for field in raw.as_object().unwrap().keys() {
        let mut absent=raw.clone();
        absent.as_object_mut().unwrap().remove(field);
        cases.push(outcome(absent));
        let mut null=raw.clone();
        null[field]=Value::Null;
        cases.push(outcome(null));
        let mut number=raw.clone();
        number[field]=json!(1.25);
        cases.push(outcome(number));
    }
    let trace=raw["trace"].as_array().unwrap();
    for (index,_) in trace.iter().enumerate().take(7) {
        for field in ["hash","phase","subject","obligation","observations","unexpected"] {
            let mut changed=raw.clone();
            changed["trace"][index][field]=json!({"unexpected":[]});
            cases.push(outcome(changed));
        }
    }
    let mut samples=Vec::new();
    for i in 0..136 {
        let input=raw.clone();
        let start=Instant::now();
        let record=DecisionRecord::from_value(black_box(input)).unwrap();
        let nanos=u64::try_from(start.elapsed().as_nanos()).unwrap();
        assert_eq!(record.as_json(),&raw);
        black_box(record);
        if i>=8 { samples.push(nanos); }
    }
    println!("{}",json!({"format":"core038.resident156-decoder.v1","expected":expected,
                        "malformed_and_optional":cases,"samples_ns":samples}));
}
