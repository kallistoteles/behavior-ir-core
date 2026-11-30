#![allow(dead_code)]
pub use behavior_core::wire;
#[path = "@ORIGINAL@"] mod original;
#[path = "@CANDIDATE@"] mod candidate;

fn main() {
    let old = original::NominalInfo {name:"Money".into(),
        underlying:original::Prim::Decimal, ops:1, scale:Some(2), hash:[7;32]};
    let new = candidate::NominalInfo {name:"Money".into(),
        underlying:candidate::Prim::Decimal, ops:1, scale:Some(2), hash:[7;32]};
    let original = old.has(original::ops::ORDER);
    let mutant = new.has(candidate::ops::ORDER);
    assert!(original);
    assert!(!mutant);
    println!("{}", serde_json::json!({"format":"core038.typing-permission-native-counterexample.v1",
        "original":original,"mutant":mutant,"actual_compiled_counterexample":true,
        "scope":"Deliberate private wrong ORDER constant1→2 with exact same raw metadata. This probes actual bit meaning, not only structural identity. Not a production defect or universal conformance result"}));
}
