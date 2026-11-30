#![allow(dead_code)]
pub use behavior_core::wire;
#[path = "@ORIGINAL@"] mod original;
#[path = "@CANDIDATE@"] mod candidate;
use std::sync::Arc;

fn main() {
    let old = |scale| original::Type::Nominal(Arc::new(original::NominalInfo {
        name:"Money".into(), underlying:original::Prim::Decimal, ops:15,
        scale:Some(scale), hash:[7;32],
    }));
    let new = |scale| candidate::Type::Nominal(Arc::new(candidate::NominalInfo {
        name:"Money".into(), underlying:candidate::Prim::Decimal, ops:15,
        scale:Some(scale), hash:[7;32],
    }));
    let original = old(2) == old(3);
    let mutant = new(2) == new(3);
    assert!(!original);
    assert!(mutant);
    println!("{}", serde_json::json!({"format":"core038.typing-metadata-native-counterexample.v1",
        "original":original,"mutant":mutant,"actual_compiled_counterexample":true,
        "scope":"Deliberate private metadata omission, with equal hash and all other fields equal. Two valid scales; no hash-injectivity assumption. Not a production defect or universal conformance result"}));
}
