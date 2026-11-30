#![allow(dead_code)]
pub use behavior_core::wire;
#[path = "@ORIGINAL@"] mod original;
#[path = "@CANDIDATE@"] mod candidate;
fn main() {
    let expected = original::type_of_op(&original::OpSig::Some,
        &[original::Type::Exact(original::Unit::Dimensionless)]);
    let mutant = candidate::type_of_op(&candidate::OpSig::Some,
        &[candidate::Type::Exact(candidate::Unit::Dimensionless)]);
    assert!(matches!(expected, Err(original::TypeCode::LossyConversion)));
    assert!(matches!(mutant, Ok((candidate::Type::Option(_), _))));
    println!("{}", serde_json::json!({"format":"core038.dispatch-native-counterexample.v1",
        "original":format!("{:?}",expected),"mutant":format!("{:?}",mutant),
        "actual_compiled_counterexample":true,"whole_product_complete":false}));
}
