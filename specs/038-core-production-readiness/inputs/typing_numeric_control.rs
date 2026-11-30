#![allow(dead_code)]
pub use behavior_core::wire;
#[path = "@ORIGINAL@"] mod original;
#[path = "@CANDIDATE@"] mod candidate;

fn main() {
    let original = original::Type::Int.is_numeric();
    let mutant = candidate::Type::Int.is_numeric();
    assert!(original);
    assert!(!mutant);
    println!("{}", serde_json::json!({"format":"core038.typing-numeric-native-counterexample.v1",
        "original":original,"mutant":mutant,"actual_compiled_counterexample":true,
        "scope":"One deliberate private wrong-source Int numeric classifier. Not a production defect or universal conformance result"}));
}
