//! Semantic types and the typing rules of data-model.md → Typing rules.
//!
//! The engine provides type construction; domains provide types. Nominal types carry their
//! declared operations, so `Money + Money` can be valid while `Money + Decimal` is not.

use std::fmt;
use std::sync::Arc;

use serde_json::{Value, json};

/// A 32-byte content hash.
pub type Hash = [u8; 32];

/// Explicit semantic profile retained through admission, identity and evaluation.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, serde::Serialize)]
pub enum SemanticProfile {
    #[default]
    Legacy,
    CommandIntents,
}

/// `"sha256:" + lowercase hex`.
pub fn hash_display(h: &Hash) -> String {
    let mut s = String::with_capacity(71);
    s.push_str("sha256:");
    for b in h {
        s.push_str(&format!("{b:02x}"));
    }
    s
}

/// Operation bits a nominal type may declare (equality is always available).
pub mod ops {
    pub const ORDER: u8 = 1;
    pub const ADD: u8 = 2;
    pub const SCALE: u8 = 4;
    pub const RATIO: u8 = 8;

    pub fn parse(name: &str) -> Option<u8> {
        Some(match name {
            "order" => ORDER,
            "add" => ADD,
            "scale" => SCALE,
            "ratio" => RATIO,
            _ => return None,
        })
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Prim {
    #[cfg_attr(core038_analysis, aeneas::rename("PrimBool"))]
    Bool,
    Int,
    Decimal,
    String,
}

impl Prim {
    pub fn is_numeric(self) -> bool {
        matches!(self, Prim::Int | Prim::Decimal)
    }

    pub fn to_type(self) -> Type {
        match self {
            Prim::Bool => Type::Bool,
            Prim::Int => Type::Int,
            Prim::Decimal => Type::Decimal,
            Prim::String => Type::String,
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EnumInfo {
    pub name: String,
    pub values: Vec<String>,
    pub hash: Hash,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct NominalInfo {
    pub name: String,
    pub underlying: Prim,
    pub ops: u8,
    /// Fixed scale (0–28) of a decimal-based nominal: its values lie on the grid `10^-scale`.
    pub scale: Option<u8>,
    pub hash: Hash,
}

impl NominalInfo {
    pub fn has(&self, op: u8) -> bool {
        self.ops & op != 0
    }
}

/// The unit of an exact value.
#[derive(Debug, Clone, PartialEq, Eq)]
#[cfg_attr(core038_analysis, aeneas::rename("QuantityUnit"))]
pub enum Unit {
    /// A dimensionless exact number (`Exact<Decimal>`), e.g. a ratio of two amounts.
    Dimensionless,
    /// An exact quantity of a decimal nominal type (`Exact<Money>`).
    Nominal(Arc<NominalInfo>),
}

impl Unit {
    pub fn nominal(&self) -> Option<&Arc<NominalInfo>> {
        match self {
            Unit::Nominal(n) => Some(n),
            Unit::Dimensionless => None,
        }
    }
}

/// The fixed-scale nominal of a type, if it is one.
pub fn fixed_scale(t: &Type) -> Option<&Arc<NominalInfo>> {
    match t {
        Type::Nominal(n) if n.scale.is_some() => Some(n),
        _ => None,
    }
}

#[derive(Debug, PartialEq, Eq)]
pub enum Type {
    #[cfg_attr(core038_analysis, aeneas::rename("BoolType"))]
    Bool,
    Int,
    Decimal,
    String,
    Option(Box<Type>),
    Enum(Arc<EnumInfo>),
    Nominal(Arc<NominalInfo>),
    /// An exact value with a unit: a decimal nominal, or dimensionless (exact ratio / number).
    /// Never an input or a field type; leaves the exact domain through `rescale` or a store
    /// proven lossless at admission.
    Exact(Unit),
    Id(String),
    /// Entity instances; only valid as parameter types.
    Entity(String),
}

impl Clone for Type {
    fn clone(&self) -> Self {
        match self {
            Type::Bool => Type::Bool,
            Type::Int => Type::Int,
            Type::Decimal => Type::Decimal,
            Type::String => Type::String,
            Type::Option(inner) => Type::Option(Box::new((**inner).clone())),
            Type::Enum(info) => Type::Enum(Arc::clone(info)),
            Type::Nominal(info) => Type::Nominal(Arc::clone(info)),
            Type::Exact(unit) => Type::Exact(unit.clone()),
            Type::Id(name) => Type::Id(name.clone()),
            Type::Entity(name) => Type::Entity(name.clone()),
        }
    }
}

impl Type {
    pub fn is_numeric(&self) -> bool {
        matches!(self, Type::Int | Type::Decimal)
    }

    /// The wire form of the type (names instead of declaration hashes).
    pub fn to_wire_type(&self) -> crate::wire::WType {
        use crate::wire::WType;
        match self {
            Type::Bool => WType::Bool,
            Type::Int => WType::Int,
            Type::Decimal => WType::Decimal,
            Type::String => WType::String,
            Type::Option(inner) => WType::Option(Box::new(inner.to_wire_type())),
            Type::Enum(e) => WType::Enum(e.name.clone()),
            Type::Nominal(n) => WType::Nominal(n.name.clone()),
            Type::Exact(u) => WType::Exact(u.nominal().map(|n| n.name.clone())),
            Type::Id(e) => WType::Id(e.clone()),
            Type::Entity(e) => WType::Entity(e.clone()),
        }
    }

    /// The wire JSON form of the type (`{"t": ...}`).
    pub fn to_wire_json(&self) -> Value {
        match self {
            Type::Bool => json!({"t": "bool"}),
            Type::Int => json!({"t": "int"}),
            Type::Decimal => json!({"t": "decimal"}),
            Type::String => json!({"t": "string"}),
            Type::Option(inner) => json!({"t": "option", "of": inner.to_wire_json()}),
            Type::Enum(e) => json!({"t": "enum", "name": e.name}),
            Type::Nominal(n) => json!({"t": "nominal", "name": n.name}),
            Type::Exact(Unit::Nominal(n)) => json!({"t": "exact", "name": n.name}),
            Type::Exact(Unit::Dimensionless) => json!({"t": "exact"}),
            Type::Id(e) => json!({"t": "id", "entity": e}),
            Type::Entity(e) => json!({"t": "entity", "name": e}),
        }
    }
}

impl fmt::Display for Type {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Type::Bool => f.write_str("Bool"),
            Type::Int => f.write_str("Int"),
            Type::Decimal => f.write_str("Decimal"),
            Type::String => f.write_str("String"),
            Type::Option(inner) => write!(f, "Option<{inner}>"),
            Type::Enum(e) => f.write_str(&e.name),
            Type::Nominal(n) => f.write_str(&n.name),
            Type::Exact(Unit::Nominal(n)) => write!(f, "Exact<{}>", n.name),
            Type::Exact(Unit::Dimensionless) => f.write_str("Exact<Decimal>"),
            Type::Id(e) => write!(f, "Id<{e}>"),
            Type::Entity(e) => f.write_str(e),
        }
    }
}

/// Implicit conversion applied to an operand; made explicit in the semantic IR.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Conv {
    Keep,
    ToDecimal,
    Some,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CmpOp {
    Eq,
    Ne,
    Lt,
    Le,
    Gt,
    Ge,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ArithOp {
    Add,
    Sub,
    Mul,
    Div,
}

/// The shape of an operation for typing purposes.
#[derive(Debug, Clone)]
pub enum OpSig {
    Cmp(CmpOp),
    Arith(ArithOp),
    And,
    Or,
    Not,
    In { count: usize },
    IsNone,
    IsSome,
    ValueOr,
    Some,
    ToDecimal,
    Wrap(Arc<NominalInfo>),
    Unwrap,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TypeCode {
    TypeMismatch,
    OpNotAllowed,
    EmptyIn,
    NestedOption,
    /// A lossy narrowing to a fixed-scale type without `rescale`.
    LossyConversion,
}

impl TypeCode {
    pub fn as_str(self) -> &'static str {
        match self {
            TypeCode::TypeMismatch => "TYPE_MISMATCH",
            TypeCode::OpNotAllowed => "OP_NOT_ALLOWED",
            TypeCode::EmptyIn => "EMPTY_IN",
            TypeCode::NestedOption => "NESTED_OPTION",
            TypeCode::LossyConversion => "LOSSY_CONVERSION",
        }
    }
}

pub type Typed = Result<(Type, Vec<Conv>), TypeCode>;

/// Checks that a type is well formed (no `Option<Option<T>>`).
pub fn check_type(t: &Type) -> Result<(), TypeCode> {
    match t {
        Type::Option(inner) if matches!(**inner, Type::Option(_)) => Err(TypeCode::NestedOption),
        Type::Option(inner) => check_type(inner),
        _ => Ok(()),
    }
}

/// How a value of type `actual` can be used where `expected` is required.
pub fn coerce(expected: &Type, actual: &Type) -> Option<Conv> {
    if expected == actual {
        return Some(Conv::Keep);
    }
    match (expected, actual) {
        (Type::Decimal, Type::Int) => Some(Conv::ToDecimal),
        (Type::Option(inner), a) if **inner == *a => Some(Conv::Some),
        _ => None,
    }
}

fn numeric_conv(t: &Type) -> Conv {
    if *t == Type::Int { Conv::ToDecimal } else { Conv::Keep }
}

fn one_operand(operands: &[Type]) -> Result<&Type, TypeCode> {
    if operands.len() != 1 { return Err(TypeCode::TypeMismatch); }
    match operands.get(0) { Some(a) => Ok(a), None => Err(TypeCode::TypeMismatch) }
}

fn two_operands(operands: &[Type]) -> Result<(&Type, &Type), TypeCode> {
    if operands.len() != 2 { return Err(TypeCode::TypeMismatch); }
    match (operands.get(0), operands.get(1)) {
        (Some(a), Some(b)) => Ok((a, b)), _ => Err(TypeCode::TypeMismatch)
    }
}

enum Arity<'a> { One(&'a Type), Two(&'a Type, &'a Type), Other }
fn arity(operands: &[Type]) -> Arity<'_> {
    if operands.len() == 1 {
        match operands.get(0) { Some(a) => Arity::One(a), None => Arity::Other }
    } else if operands.len() == 2 {
        match (operands.get(0), operands.get(1)) {
            (Some(a), Some(b)) => Arity::Two(a, b), _ => Arity::Other
        }
    } else { Arity::Other }
}

fn all_bool(operands: &[Type]) -> bool {
    let mut index = 0;
    while let Some(operand) = operands.get(index) {
        if *operand != Type::Bool { return false; }
        index += 1;
    }
    true
}

fn keep_two() -> Vec<Conv> { vec![Conv::Keep, Conv::Keep] }
fn exact_of(n: &Arc<NominalInfo>) -> Type { Type::Exact(Unit::Nominal(n.clone())) }
fn dimensionless() -> Type { Type::Exact(Unit::Dimensionless) }

fn promote(a: &Type, b: &Type) -> Vec<Conv> {
    if *a == Type::Int && *b == Type::Int {
        vec![Conv::Keep, Conv::Keep]
    } else {
        vec![numeric_conv(a), numeric_conv(b)]
    }
}

fn nominal_pair<'a>(a: &'a Type, b: &Type) -> Option<&'a Arc<NominalInfo>> {
    match (a, b) {
        (Type::Nominal(x), Type::Nominal(y)) if x == y => Some(x),
        _ => None,
    }
}

fn scale_conv(n: &NominalInfo, scalar: &Type) -> Conv {
    if n.underlying == Prim::Decimal && *scalar == Type::Int {
        Conv::ToDecimal
    } else {
        Conv::Keep
    }
}

/// How an operand takes part in exact arithmetic.
enum K<'a> {
    /// `Int` or `Decimal`: a plain number, lifted exactly.
    Num,
    /// `Exact<Decimal>`: a dimensionless exact ratio / number.
    Ratio,
    /// A decimal nominal value (`false`) or an exact quantity (`true`) of a nominal unit.
    Unit(&'a Arc<NominalInfo>, bool),
    Other,
}

fn kind(t: &Type) -> K<'_> {
    match t {
        Type::Int | Type::Decimal => K::Num,
        Type::Exact(Unit::Dimensionless) => K::Ratio,
        Type::Exact(Unit::Nominal(n)) => K::Unit(n, true),
        Type::Nominal(n) if n.underlying == Prim::Decimal => K::Unit(n, false),
        _ => K::Other,
    }
}

/// Typing of decimal arithmetic, fixed-scale values, exact quantities, and exact ratios
/// (specs/004-exact-arithmetic-closure/contracts/numeric-semantics.md → Typing); `None` when the
/// general rules apply (integers, comparisons without exact or fixed-scale operands, non-numeric
/// operations).
fn exact_op(sig: &OpSig, operands: &[Type]) -> Option<Typed> {
    let result = exact_op_inner(sig, operands)?;
    let mut fixed_context = false;
    let mut index = 0;
    while let Some(operand) = operands.get(index) {
        let fixed = match operand {
            Type::Exact(Unit::Nominal(n)) => n.scale.is_some(),
            t => fixed_scale(t).is_some(),
        };
        if fixed { fixed_context = true; break; }
        index += 1;
    }
    let lift = matches!(sig, OpSig::Arith(_) | OpSig::Cmp(_)) && !fixed_context;
    let (ty, convs) = match result {
        Ok(pair) => pair,
        Err(error) => return Some(Err(error)),
    };
    if !lift { return Some(Ok((ty, convs))); }
    let mut converted = Vec::new();
    let mut index = 0;
    while let Some(operand) = operands.get(index) {
        converted.push(numeric_conv(operand));
        index += 1;
    }
    Some(Ok((ty, converted)))
}

fn comparison_fixed(t: &Type) -> bool {
    match t {
        Type::Exact(Unit::Nominal(n)) => n.scale.is_some(),
        Type::Nominal(n) if n.underlying == Prim::Decimal => n.scale.is_some(),
        _ => false,
    }
}
fn arithmetic_engaged(t: &Type) -> bool {
    match t {
        Type::Decimal | Type::Exact(_) => true,
        Type::Nominal(n) => n.underlying == Prim::Decimal,
        _ => false,
    }
}

fn exact_op_inner(sig: &OpSig, operands: &[Type]) -> Option<Typed> {
    use TypeCode::*;
    let mut any_exact = false;
    let mut index = 0;
    while let Some(t) = operands.get(index) {
        if matches!(t, Type::Exact(_)) { any_exact = true; break; }
        index += 1;
    }
    // Comparisons keep the general rules unless an exact or fixed-scale operand is involved.
    let mut cmp_engaged = any_exact;
    if !cmp_engaged {
        let mut index = 0;
        while let Some(t) = operands.get(index) {
            if comparison_fixed(t) {
                cmp_engaged = true;
                break;
            }
            index += 1;
        }
    }
    // Arithmetic is exact as soon as a decimal (plain, nominal, or exact) is involved.
    let mut arith_engaged = false;
    let mut index = 0;
    while let Some(t) = operands.get(index) {
        if arithmetic_engaged(t) {
            arith_engaged = true;
            break;
        }
        index += 1;
    }
    match (sig, arity(operands)) {
        (OpSig::Wrap(n), Arity::One(a)) if n.scale.is_some() => Some(match kind(a) {
            // An integer is on every grid (range-checked at runtime).
            _ if *a == Type::Int => Ok((Type::Nominal(n.clone()), vec![Conv::ToDecimal])),
            // Attaching the unit to an exact ratio is lossless (the result stays exact).
            K::Ratio => Ok((exact_of(n), vec![Conv::Keep])),
            // A decimal or exact value may be off the grid: narrowing needs a rescale.
            _ if matches!(a, Type::Decimal | Type::Exact(_)) => Err(LossyConversion),
            _ => Err(TypeMismatch),
        }),
        (OpSig::Wrap(n), Arity::One(Type::Exact(Unit::Dimensionless))) if n.underlying == Prim::Decimal => {
            Some(Ok((exact_of(n), vec![Conv::Keep])))
        }
        (OpSig::Cmp(_), _) if !cmp_engaged => None,
        (OpSig::Arith(_), _) if !arith_engaged => None,
        (OpSig::Cmp(c), Arity::Two(a, b)) => Some(match (kind(a), kind(b)) {
            (K::Unit(x, _), K::Unit(y, _)) if x != y => Err(TypeMismatch),
            (K::Unit(x, _), K::Unit(..)) => {
                if matches!(c, CmpOp::Eq | CmpOp::Ne) || x.has(ops::ORDER) {
                    Ok((Type::Bool, keep_two()))
                } else {
                    Err(OpNotAllowed)
                }
            }
            (K::Ratio | K::Num, K::Ratio | K::Num) => Ok((Type::Bool, keep_two())),
            _ => Err(TypeMismatch),
        }),
        (OpSig::Arith(ArithOp::Add | ArithOp::Sub), Arity::Two(a, b)) => Some(match (kind(a), kind(b)) {
            (K::Unit(x, _), K::Unit(y, _)) if x != y => Err(TypeMismatch),
            (K::Unit(x, ea), K::Unit(_, eb)) => {
                if !x.has(ops::ADD) {
                    Err(OpNotAllowed)
                } else if !ea && !eb && x.scale.is_some() {
                    // F ± F stays on the grid.
                    Ok((Type::Nominal(x.clone()), keep_two()))
                } else {
                    Ok((exact_of(x), keep_two()))
                }
            }
            (K::Ratio | K::Num, K::Ratio | K::Num) => Ok((dimensionless(), keep_two())),
            _ => Err(TypeMismatch),
        }),
        (OpSig::Arith(ArithOp::Mul), Arity::Two(a, b)) => Some(match (kind(a), kind(b)) {
            (K::Unit(n, e), K::Num) | (K::Num, K::Unit(n, e)) => {
                let scalar = if a.is_numeric() { a } else { b };
                if !n.has(ops::SCALE) {
                    Err(OpNotAllowed)
                } else if !e && *scalar == Type::Int && n.scale.is_some() {
                    // F × I stays on the grid.
                    Ok((Type::Nominal(n.clone()), keep_two()))
                } else {
                    Ok((exact_of(n), keep_two()))
                }
            }
            (K::Unit(n, _), K::Ratio) | (K::Ratio, K::Unit(n, _)) => {
                if n.has(ops::SCALE) {
                    Ok((exact_of(n), keep_two()))
                } else {
                    Err(OpNotAllowed)
                }
            }
            (K::Ratio | K::Num, K::Ratio | K::Num) => Ok((dimensionless(), keep_two())),
            _ => Err(TypeMismatch),
        }),
        (OpSig::Arith(ArithOp::Div), Arity::Two(a, b)) => Some(match (kind(a), kind(b)) {
            (K::Unit(x, _), K::Unit(y, _)) if x != y => Err(TypeMismatch),
            (K::Unit(x, _), K::Unit(..)) => {
                if x.has(ops::RATIO) {
                    Ok((dimensionless(), keep_two()))
                } else {
                    Err(OpNotAllowed)
                }
            }
            (K::Unit(n, _), K::Num | K::Ratio) => {
                if n.has(ops::SCALE) {
                    Ok((exact_of(n), keep_two()))
                } else {
                    Err(OpNotAllowed)
                }
            }
            (K::Ratio | K::Num, K::Ratio | K::Num) => Ok((dimensionless(), keep_two())),
            _ => Err(TypeMismatch),
        }),
        // Erasing the nominal unit of an exact value is not an implicit coercion (research R2).
        (OpSig::Unwrap, Arity::One(Type::Exact(_))) => Some(Err(LossyConversion)),
        (OpSig::Some, Arity::One(Type::Exact(_))) => Some(Err(LossyConversion)),
        (OpSig::ValueOr, Arity::Two(_, Type::Exact(_))) => Some(Err(LossyConversion)),
        _ if any_exact => Some(Err(TypeMismatch)),
        _ => None,
    }
}

/// The result type of an operation and the conversions to apply to its operands.
fn type_equality(operands: &[Type]) -> Typed {
    use TypeCode::*;
{
            let (a, b) = two_operands(operands)?;
            if matches!(a, Type::Entity(_)) || matches!(b, Type::Entity(_)) {
                return Err(TypeMismatch);
            }
            if a == b {
                return Ok((Type::Bool, vec![Conv::Keep, Conv::Keep]));
            }
            if a.is_numeric() && b.is_numeric() {
                return Ok((Type::Bool, promote(a, b)));
            }
            match (a, b) {
                (Type::Option(inner), other) if **inner == *other => {
                    Ok((Type::Bool, vec![Conv::Keep, Conv::Some]))
                }
                (other, Type::Option(inner)) if **inner == *other => {
                    Ok((Type::Bool, vec![Conv::Some, Conv::Keep]))
                }
                _ => Err(TypeMismatch),
            }
        }
}

fn type_ordering(operands: &[Type]) -> Typed {
    use TypeCode::*;
{
            let (a, b) = two_operands(operands)?;
            if a.is_numeric() && b.is_numeric() {
                return Ok((Type::Bool, promote(a, b)));
            }
            match nominal_pair(a, b) {
                Some(n) if n.has(ops::ORDER) => Ok((Type::Bool, vec![Conv::Keep, Conv::Keep])),
                Some(_) => Err(OpNotAllowed),
                None => Err(TypeMismatch),
            }
        }
}

fn type_add_sub(operands: &[Type]) -> Typed {
    use TypeCode::*;
{
            let (a, b) = two_operands(operands)?;
            if *a == Type::Int && *b == Type::Int {
                return Ok((Type::Int, vec![Conv::Keep, Conv::Keep]));
            }
            if a.is_numeric() && b.is_numeric() {
                return Ok((Type::Decimal, promote(a, b)));
            }
            match nominal_pair(a, b) {
                Some(n) if n.has(ops::ADD) => Ok((a.clone(), vec![Conv::Keep, Conv::Keep])),
                Some(_) => Err(OpNotAllowed),
                None => Err(TypeMismatch),
            }
        }
}

fn type_multiply(operands: &[Type]) -> Typed {
    use TypeCode::*;
{
            let (a, b) = two_operands(operands)?;
            if *a == Type::Int && *b == Type::Int {
                return Ok((Type::Int, vec![Conv::Keep, Conv::Keep]));
            }
            if a.is_numeric() && b.is_numeric() {
                return Ok((Type::Decimal, promote(a, b)));
            }
            let (n, scalar, nominal_first) = match (a, b) {
                (Type::Nominal(n), s) if s.is_numeric() => (n, s, true),
                (s, Type::Nominal(n)) if s.is_numeric() => (n, s, false),
                _ => return Err(TypeMismatch),
            };
            if !n.has(ops::SCALE) {
                return Err(OpNotAllowed);
            }
            if *scalar == Type::Decimal && n.underlying != Prim::Decimal {
                return Err(TypeMismatch);
            }
            let c = scale_conv(n, scalar);
            let convs = if nominal_first {
                vec![Conv::Keep, c]
            } else {
                vec![c, Conv::Keep]
            };
            Ok((Type::Nominal(n.clone()), convs))
        }
}

fn type_divide(operands: &[Type]) -> Typed {
    use TypeCode::*;
{
            let (a, b) = two_operands(operands)?;
            // I ÷ I and integer-nominal ratios are exact ratios (decimal operands are typed by
            // `exact_op`).
            let ratio = Type::Exact(Unit::Dimensionless);
            if a.is_numeric() && b.is_numeric() {
                // Both are integers here (decimal operands are typed by `exact_op`).
                return Ok((ratio, vec![Conv::ToDecimal, Conv::ToDecimal]));
            }
            if let Some(n) = nominal_pair(a, b) {
                return if n.has(ops::RATIO) {
                    Ok((ratio, vec![Conv::Keep, Conv::Keep]))
                } else {
                    Err(OpNotAllowed)
                };
            }
            match (a, b) {
                (Type::Nominal(n), s) if s.is_numeric() => {
                    if !n.has(ops::SCALE) {
                        Err(OpNotAllowed)
                    } else if n.underlying != Prim::Decimal {
                        Err(TypeMismatch)
                    } else {
                        Ok((a.clone(), vec![Conv::Keep, scale_conv(n, s)]))
                    }
                }
                _ => Err(TypeMismatch),
            }
        }
}

fn type_boolean(operands: &[Type]) -> Typed {
    use TypeCode::*;
{
            if operands.len() >= 2 && all_bool(operands) {
                Ok((Type::Bool, vec![Conv::Keep; operands.len()]))
            } else {
                Err(TypeMismatch)
            }
        }
}

fn type_not(operands: &[Type]) -> Typed {
    use TypeCode::*;
match one_operand(operands)? {
            Type::Bool => Ok((Type::Bool, vec![Conv::Keep])),
            _ => Err(TypeMismatch),
        }
}

fn type_in(count: &usize, operands: &[Type]) -> Typed {
    use TypeCode::*;
{
            let a = one_operand(operands)?;
            if *count == 0 {
                return Err(EmptyIn);
            }
            match a {
                Type::Option(_) | Type::Entity(_) => Err(TypeMismatch),
                _ => Ok((Type::Bool, vec![Conv::Keep])),
            }
        }
}

fn type_presence(operands: &[Type]) -> Typed {
    use TypeCode::*;
match one_operand(operands)? {
            Type::Option(_) => Ok((Type::Bool, vec![Conv::Keep])),
            _ => Err(TypeMismatch),
        }
}

fn type_default(operands: &[Type]) -> Typed {
    use TypeCode::*;
{
            let (a, b) = two_operands(operands)?;
            match a {
                Type::Option(inner) => match coerce(inner, b) {
                    Some(c @ (Conv::Keep | Conv::ToDecimal)) => {
                        Ok(((**inner).clone(), vec![Conv::Keep, c]))
                    }
                    _ => Err(TypeMismatch),
                },
                _ => Err(TypeMismatch),
            }
        }
}

fn type_some(operands: &[Type]) -> Typed {
    use TypeCode::*;
match one_operand(operands)? {
            Type::Option(_) => Err(NestedOption),
            Type::Entity(_) => Err(TypeMismatch),
            t => Ok((Type::Option(Box::new(t.clone())), vec![Conv::Keep])),
        }
}

fn type_to_decimal(operands: &[Type]) -> Typed {
    use TypeCode::*;
match one_operand(operands)? {
            Type::Int => Ok((Type::Decimal, vec![Conv::Keep])),
            _ => Err(TypeMismatch),
        }
}

fn type_wrap(n: &Arc<NominalInfo>, operands: &[Type]) -> Typed {
    use TypeCode::*;
{
            let a = one_operand(operands)?;
            match coerce(&n.underlying.to_type(), a) {
                Some(c @ (Conv::Keep | Conv::ToDecimal)) => Ok((Type::Nominal(n.clone()), vec![c])),
                _ => Err(TypeMismatch),
            }
        }
}

fn type_unwrap(operands: &[Type]) -> Typed {
    use TypeCode::*;
match one_operand(operands)? {
            Type::Nominal(n) => Ok((n.underlying.to_type(), vec![Conv::Keep])),
            _ => Err(TypeMismatch),
        }
}

pub fn type_of_op(sig: &OpSig, operands: &[Type]) -> Typed {
    if let Some(result) = exact_op(sig, operands) { return result; }
    match sig {
        OpSig::Cmp(CmpOp::Eq | CmpOp::Ne) => type_equality(operands),
        OpSig::Cmp(_) => type_ordering(operands),
        OpSig::Arith(ArithOp::Add | ArithOp::Sub) => type_add_sub(operands),
        OpSig::Arith(ArithOp::Mul) => type_multiply(operands),
        OpSig::Arith(ArithOp::Div) => type_divide(operands),
        OpSig::And | OpSig::Or => type_boolean(operands),
        OpSig::Not => type_not(operands),
        OpSig::In { count } => type_in(count, operands),
        OpSig::IsNone | OpSig::IsSome => type_presence(operands),
        OpSig::ValueOr => type_default(operands),
        OpSig::Some => type_some(operands),
        OpSig::ToDecimal => type_to_decimal(operands),
        OpSig::Wrap(n) => type_wrap(n, operands),
        OpSig::Unwrap => type_unwrap(operands),
    }
}
