//! Focused clone conformance checks, compiled against the complete private Core modules.
use crate::semantic::expr::{Expr, ExprKind, FoldOp, QueryKind, QueryNode, SetOp};
use crate::semantic::types::{ArithOp, CmpOp, Type};
use crate::semantic::value::Value;
use crate::wire::{LambdaOp, Loc, OpName, WExpr, WExprKind, WType};

fn loc() -> Loc {
    Loc { file: "clone/å\0source".into(), line: u64::MAX }
}
fn expr(kind: ExprKind) -> Expr {
    // Deliberately retain a non-derived hash: cloning must never rehash or normalize.
    Expr { kind, ty: Type::Bool, hash: [171; 32], loc: loc() }
}
fn leaf() -> Expr { expr(ExprKind::Param("p".into())) }
fn query(kind: QueryKind) -> QueryNode {
    QueryNode { kind, entity: "E".into(), hash: [91; 32], loc: loc() }
}
fn qleaf() -> QueryNode { query(QueryKind::Select) }
fn wire(kind: WExprKind) -> WExpr { WExpr { kind, loc: loc() } }
fn wleaf() -> WExpr { wire(WExprKind::Param("p".into())) }

#[test]
fn clone_every_semantic_constructor_and_retained_metadata() {
    let b = || Box::new(leaf());
    let qb = || Box::new(qleaf());
    let forms = vec![
        ExprKind::Lit(Value::Bool(true)),
        ExprKind::Field { param: "p".into(), field: "f".into() },
        ExprKind::Param("p".into()),
        ExprKind::DerivedRef { name: "d".into(), target: [37; 32], args: vec!["b".into(), "a".into(), "b".into()] },
        ExprKind::Cmp(CmpOp::Eq, b(), b()), ExprKind::Arith(ArithOp::Add, b(), b()),
        ExprKind::And(vec![leaf(), leaf()]), ExprKind::Or(vec![]), ExprKind::Not(b()),
        ExprKind::In(b(), vec![Value::Bool(true), Value::Bool(false)]),
        ExprKind::IsNone(b()), ExprKind::IsSome(b()), ExprKind::ValueOr(b(), b()),
        ExprKind::Some(b()), ExprKind::ToDecimal(b()), ExprKind::Wrap(b()), ExprKind::Unwrap(b()),
        ExprKind::Rescale { arg: b(), rounding: crate::exact::Rounding::Floor },
        ExprKind::Exists(b()), ExprKind::Referenced(b()), ExprKind::Count(qb()),
        ExprKind::Fold { op: FoldOp::All, query: qb(), param: "c".into(), body: b() },
        ExprKind::StrictUnwrap(b()),
        ExprKind::EnumMap { arg: b(), mapping: vec![("z".into(), "a".into()), ("z".into(), "b".into())], strict: true },
    ];
    assert_eq!(forms.len(), 24);
    for kind in forms {
        let source = expr(kind);
        let direct = crate::semantic::expr::clone_expr(&source);
        let cloned = source.clone();
        assert_eq!(format!("{source:?}"), format!("{direct:?}"));
        assert_eq!(format!("{source:?}"), format!("{cloned:?}"));
        assert_eq!(source.hash, cloned.hash);
        assert_eq!(source.loc, cloned.loc);
        assert_eq!(source.ty, cloned.ty);
        assert_eq!(format!("{:?}", source.kind), format!("{:?}", source.kind.clone()));
    }
}

#[test]
fn clone_every_query_constructor_and_mutual_recursion() {
    let forms = vec![QueryKind::Select,
        QueryKind::Where { base: Box::new(qleaf()), param: "c".into(), body: Box::new(expr(ExprKind::Count(Box::new(qleaf())))) },
        QueryKind::Set { op: SetOp::Difference, a: Box::new(qleaf()), b: Box::new(query(QueryKind::Where {
            base: Box::new(qleaf()), param: "c".into(), body: Box::new(leaf()) })) }];
    assert_eq!(forms.len(), 3);
    for kind in forms {
        let source = query(kind);
        let direct = crate::semantic::expr::clone_query(&source);
        let mut cloned = source.clone();
        assert_eq!(format!("{source:?}"), format!("{direct:?}"));
        assert_eq!(format!("{source:?}"), format!("{cloned:?}"));
        assert_eq!(format!("{:?}", source.kind), format!("{:?}", source.kind.clone()));
        cloned.entity.push_str("changed");
        assert_eq!(source.entity, "E");
        assert_eq!(source.hash, [91; 32]);
        assert_eq!(source.loc, loc());
    }
}

#[test]
fn clone_every_wire_constructor_with_exact_serialization() {
    let b = || Box::new(wleaf());
    let forms = vec![
        WExprKind::Lit { ty: WType::String, value: serde_json::json!({"b": [true, null], "a": "å\u{0}"}) },
        WExprKind::Field { param: "p".into(), field: "f".into() }, WExprKind::Param("p".into()),
        WExprKind::Derived { name: "d".into(), args: vec!["b".into(), "a".into(), "b".into()] },
        WExprKind::Op { op: OpName::And, args: vec![wleaf(), wleaf()] },
        WExprKind::In { arg: b(), values: vec![serde_json::json!([1, 2]), serde_json::json!(null)] },
        WExprKind::Wrap { nominal: "N".into(), arg: b() },
        WExprKind::Rescale { nominal: "N".into(), rounding: "floor".into(), arg: b() },
        WExprKind::Select { entity: "E".into() },
        WExprKind::Lambda { op: LambdaOp::Where, query: b(), param: "c".into(), body: b() },
        WExprKind::StrictUnwrap(b()),
        WExprKind::EnumMap { arg: b(), to: WType::Enum("T".into()), mapping: vec![("a".into(), "z".into())], strict: true },
    ];
    assert_eq!(forms.len(), 12);
    for kind in forms {
        let source = wire(kind);
        let direct = crate::wire::clone_wexpr(&source);
        let mut cloned = source.clone();
        assert_eq!(format!("{source:?}"), format!("{direct:?}"));
        assert_eq!(serde_json::to_vec(&source).unwrap(), serde_json::to_vec(&cloned).unwrap());
        assert_eq!(format!("{:?}", source.kind), format!("{:?}", source.kind.clone()));
        cloned.loc.file.clear();
        assert_eq!(source.loc, loc());
    }
}

#[test]
fn clones_have_independent_recursive_storage() {
    let source = expr(ExprKind::And(vec![leaf(), leaf()]));
    let mut target = source.clone();
    if let ExprKind::And(items) = &mut target.kind {
        items[0].loc.file.clear();
        items[0].hash = [0; 32];
        items.reverse();
        items.pop();
    } else { panic!("lost constructor") }
    if let ExprKind::And(items) = &source.kind {
        assert_eq!(items.len(), 2);
        assert_eq!(items[0].loc, loc());
        assert_eq!(items[0].hash, [171; 32]);
    } else { panic!("lost source constructor") }
    let source = wire(WExprKind::Op { op: OpName::And, args: vec![wleaf()] });
    let mut target = source.clone();
    if let WExprKind::Op { args, .. } = &mut target.kind { args[0].loc.file.clear(); }
    if let WExprKind::Op { args, .. } = &source.kind { assert_eq!(args[0].loc, loc()); }
}
