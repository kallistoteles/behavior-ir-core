#![allow(dead_code)]
mod ld8;

use std::hint::black_box;
use std::time::Instant;

type BenchResult<T> = Result<T, Box<dyn std::error::Error>>;
fn library(e: impl std::fmt::Debug) -> Box<dyn std::error::Error> {
    format!("{e:?}").into()
}

fn main() -> BenchResult<()> {
    let module=ld8::module(false,false)?;
    let expected=behavior_core::serialize::to_wire_json(&module);
    let mut samples=Vec::new();
    for index in 0..264 {
        let began=Instant::now();
        let actual=behavior_core::serialize::to_wire_json(black_box(&module));
        let elapsed=u64::try_from(began.elapsed().as_nanos())?;
        assert_eq!(actual,expected);
        if index>=8 {
            samples.push(elapsed);
        }
    }
    samples.sort_unstable();
    println!("{}",serde_json::json!({"format":"core038.resident157-module-wire.v1",
        "behavior_version": module.behavior_version(), "wire_bytes":expected.len(),"warmup":8,
        "samples":samples.len(),"p50_ns":samples[127],"p95_ns":samples[243],
        "raw_samples_ns":samples}));
    Ok(())
}
