#![allow(dead_code)]
pub use behavior_core::wire;
#[path = "@ORIGINAL@"] mod original;
#[path = "@CANDIDATE@"] mod candidate;
fn main() {
    let expected = original::type_of_op(&original::OpSig::Not, &[original::Type::Bool, original::Type::Bool]);
    let mutant = candidate::type_of_op(&candidate::OpSig::Not, &[candidate::Type::Bool, candidate::Type::Bool]);
    assert!(matches!(expected, Err(original::TypeCode::TypeMismatch)));
    assert!(matches!(mutant, Ok((candidate::Type::Bool, _))));
    println!("{}", serde_json::json!({"format":"core038.typing-arity-native-counterexample.v1",
        "original":format!("{:?}",expected),"mutant":format!("{:?}",mutant),
        "actual_compiled_counterexample":true,"whole_product_complete":false}));
}
