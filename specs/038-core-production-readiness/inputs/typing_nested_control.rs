#![allow(dead_code)]
pub use behavior_core::wire;
#[path = "@ORIGINAL@"] mod original;
#[path = "@CANDIDATE@"] mod candidate;

fn main() {
    let old = original::Type::Option(Box::new(original::Type::Option(Box::new(original::Type::Bool))));
    let new = candidate::Type::Option(Box::new(candidate::Type::Option(Box::new(candidate::Type::Bool))));
    let original = format!("{:?}", original::check_type(&old));
    let mutant = format!("{:?}", candidate::check_type(&new));
    assert_eq!(original, "Err(NestedOption)");
    assert_eq!(mutant, "Ok(())");
    println!("{}", serde_json::json!({"format":"core038.typing-nested-native-counterexample.v1",
        "original":original,"mutant":mutant,"actual_compiled_counterexample":true,
        "scope":"One deliberate private wrong-source control, not a production defect or universal conformance result"}));
}
