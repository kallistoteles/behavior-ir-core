#![allow(dead_code)]
pub use behavior_core::wire;
#[path = "@ORIGINAL@"] mod original;
#[path = "@CANDIDATE@"] mod candidate;
macro_rules! cases {
    ($owner:ident) => {{
        use $owner::{Type, Unit, OpSig, TypeCode, Conv};
        let exact = Type::Exact(Unit::Dimensionless);
        let inputs = vec![vec![], vec![Type::Bool], vec![Type::Int],
            vec![Type::Option(Box::new(Type::Bool))], vec![Type::Entity("entity".into())],
            vec![exact.clone()], vec![exact.clone(), Type::Bool], vec![Type::Bool, exact.clone()],
            vec![Type::Option(Box::new(exact))],
            vec![Type::Option(Box::new(Type::Option(Box::new(Type::Bool))))]];
        let mut neg = vec![Err(TypeCode::TypeMismatch); 10];
        neg[1] = Ok((Type::Bool, vec![Conv::Keep]));
        let mut presence = vec![Err(TypeCode::TypeMismatch); 10];
        for i in [3, 8, 9] { presence[i] = Ok((Type::Bool, vec![Conv::Keep])); }
        let mut present = vec![Err(TypeCode::TypeMismatch); 10];
        present[1] = Ok((Type::Option(Box::new(Type::Bool)), vec![Conv::Keep]));
        present[2] = Ok((Type::Option(Box::new(Type::Int)), vec![Conv::Keep]));
        for i in [3, 8, 9] { present[i] = Err(TypeCode::NestedOption); }
        present[5] = Err(TypeCode::LossyConversion);
        let mut rows = Vec::new();
        for (sig, expected) in [(OpSig::Not, neg), (OpSig::IsNone, presence.clone()),
            (OpSig::IsSome, presence), (OpSig::Some, present)] {
            for (index, (input, want)) in inputs.iter().zip(expected).enumerate() {
                let result = $owner::type_of_op(&sig, input);
                assert_eq!(result, want, "{:?} case {}", sig, index);
                rows.push(format!("{:?}/{}={:?}", sig, index, result));
            }
        }
        rows
    }};
}
fn main() {
    let original = cases!(original);
    let candidate = cases!(candidate);
    assert_eq!(original, candidate);
    println!("{}", serde_json::json!({"format":"core038.public-unary-cases.v1",
        "scenarios":original.len(),"native_invocations":original.len()+candidate.len(),
        "all_independent_expected_results_match":true,"rows":original,"whole_product_complete":false}));
}
