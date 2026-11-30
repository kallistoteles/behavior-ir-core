#![allow(dead_code)]
pub use behavior_core::wire;
#[path = "@ORIGINAL@"] mod original;
#[path = "@CANDIDATE@"] mod candidate;

fn main() {
    let original = format!("{:?}", original::coerce(&original::Type::Decimal, &original::Type::Int));
    let mutant = format!("{:?}", candidate::coerce(&candidate::Type::Decimal, &candidate::Type::Int));
    assert_eq!(original, "Some(ToDecimal)");
    assert_eq!(mutant, "Some(Keep)");
    println!("{}", serde_json::json!({"format":"core038.typing-conversion-native-counterexample.v1",
        "original":original,"mutant":mutant,"actual_compiled_counterexample":true,
        "scope":"One deliberate private wrong-source control; both accept, but produce different conversions. Not a production defect or universal conformance result"}));
}
