//! Semantic expressions: typed, resolved, and hashed at construction.

use crate::admit::hash;
use crate::semantic::types::{ArithOp, CmpOp, Hash, Type};
use crate::semantic::value::Value;
use crate::wire::Loc;

#[derive(Debug)]
pub enum ExprKind {
    Lit(Value),
    Field {
        param: String,
        field: String,
    },
    Param(String),
    /// Reference to a derived value by hash; `name` is kept for evaluation and display only.
    DerivedRef {
        name: String,
        target: Hash,
        args: Vec<String>,
    },
    Cmp(CmpOp, Box<Expr>, Box<Expr>),
    Arith(ArithOp, Box<Expr>, Box<Expr>),
    And(Vec<Expr>),
    Or(Vec<Expr>),
    Not(Box<Expr>),
    In(Box<Expr>, Vec<Value>),
    IsNone(Box<Expr>),
    IsSome(Box<Expr>),
    ValueOr(Box<Expr>, Box<Expr>),
    Some(Box<Expr>),
    ToDecimal(Box<Expr>),
    Wrap(Box<Expr>),
    Unwrap(Box<Expr>),
    /// Narrows an exact value to the fixed-scale type `ty` with an explicit rounding.
    Rescale {
        arg: Box<Expr>,
        rounding: crate::exact::Rounding,
    },
    /// `exists(id)`: `Id<T>` or `Option<Id<T>>` (an absent value gives false); on S before the
    /// effects, on S' after them (feature 006).
    Exists(Box<Expr>),
    /// `referenced(id)`: some surviving `Ref` field points at the identity (feature 006).
    Referenced(Box<Expr>),
    /// `count(query)` (feature 007).
    Count(Box<QueryNode>),
    /// A relational operator with a lambda over the candidate (feature 007). `param` is the
    /// source name of the lambda parameter (display and serialization only); in `body` the
    /// candidate is the parameter [`CANDIDATE`].
    Fold {
        op: FoldOp,
        query: Box<QueryNode>,
        param: String,
        body: Box<Expr>,
    },
    /// `strict_unwrap(x)` (migrations only, feature 009): the value of an `Option<T>`; absent is
    /// an evaluation error. A narrowing site: a verification obligation and a runtime check.
    StrictUnwrap(Box<Expr>),
    /// `enum_map(x, mapping)` / `strict_enum_map` (migrations only, feature 009): maps the values
    /// of a source enum to values of the target enum (the result type). `mapping` is in the
    /// source enum's value order; a total map covers every source value, a strict one may omit
    /// some (a narrowing site: an unmapped value is an evaluation error). An absent option stays
    /// absent.
    EnumMap {
        arg: Box<Expr>,
        mapping: Vec<(String, String)>,
        strict: bool,
    },
}

// Direct clone workers copy stored hashes and metadata without reconstruction.
pub(crate) fn clone_expr(source: &Expr) -> Expr {
    Expr {
        kind: clone_expr_kind(&source.kind),
        ty: source.ty.clone(),
        hash: source.hash,
        loc: source.loc.clone(),
    }
}

pub(crate) fn clone_query(source: &QueryNode) -> QueryNode {
    QueryNode {
        kind: clone_query_kind(&source.kind),
        entity: source.entity.clone(),
        hash: source.hash,
        loc: source.loc.clone(),
    }
}

fn clone_exprs(source: &[Expr]) -> Vec<Expr> {
    let mut result = Vec::with_capacity(source.len());
    for item in source {
        result.push(clone_expr(item));
    }
    result
}

fn clone_expr_kind(source: &ExprKind) -> ExprKind {
    match source {
        ExprKind::Lit(value) => ExprKind::Lit(value.clone()),
        ExprKind::Field { param, field } => ExprKind::Field {
            param: param.clone(),
            field: field.clone(),
        },
        ExprKind::Param(param) => ExprKind::Param(param.clone()),
        ExprKind::DerivedRef { name, target, args } => ExprKind::DerivedRef {
            name: name.clone(),
            target: *target,
            args: args.clone(),
        },
        ExprKind::Cmp(op, a, b) => {
            ExprKind::Cmp(*op, Box::new(clone_expr(a)), Box::new(clone_expr(b)))
        }
        ExprKind::Arith(op, a, b) => {
            ExprKind::Arith(*op, Box::new(clone_expr(a)), Box::new(clone_expr(b)))
        }
        ExprKind::And(items) => ExprKind::And(clone_exprs(items)),
        ExprKind::Or(items) => ExprKind::Or(clone_exprs(items)),
        ExprKind::Not(arg) => ExprKind::Not(Box::new(clone_expr(arg))),
        ExprKind::In(arg, values) => ExprKind::In(Box::new(clone_expr(arg)), values.clone()),
        ExprKind::IsNone(arg) => ExprKind::IsNone(Box::new(clone_expr(arg))),
        ExprKind::IsSome(arg) => ExprKind::IsSome(Box::new(clone_expr(arg))),
        ExprKind::ValueOr(a, b) => {
            ExprKind::ValueOr(Box::new(clone_expr(a)), Box::new(clone_expr(b)))
        }
        ExprKind::Some(arg) => ExprKind::Some(Box::new(clone_expr(arg))),
        ExprKind::ToDecimal(arg) => ExprKind::ToDecimal(Box::new(clone_expr(arg))),
        ExprKind::Wrap(arg) => ExprKind::Wrap(Box::new(clone_expr(arg))),
        ExprKind::Unwrap(arg) => ExprKind::Unwrap(Box::new(clone_expr(arg))),
        ExprKind::Rescale { arg, rounding } => ExprKind::Rescale {
            arg: Box::new(clone_expr(arg)),
            rounding: *rounding,
        },
        ExprKind::Exists(arg) => ExprKind::Exists(Box::new(clone_expr(arg))),
        ExprKind::Referenced(arg) => ExprKind::Referenced(Box::new(clone_expr(arg))),
        ExprKind::Count(query) => ExprKind::Count(Box::new(clone_query(query))),
        ExprKind::Fold {
            op,
            query,
            param,
            body,
        } => ExprKind::Fold {
            op: *op,
            query: Box::new(clone_query(query)),
            param: param.clone(),
            body: Box::new(clone_expr(body)),
        },
        ExprKind::StrictUnwrap(arg) => ExprKind::StrictUnwrap(Box::new(clone_expr(arg))),
        ExprKind::EnumMap {
            arg,
            mapping,
            strict,
        } => ExprKind::EnumMap {
            arg: Box::new(clone_expr(arg)),
            mapping: mapping.clone(),
            strict: *strict,
        },
    }
}

fn clone_query_kind(source: &QueryKind) -> QueryKind {
    match source {
        QueryKind::Select => QueryKind::Select,
        QueryKind::Where { base, param, body } => QueryKind::Where {
            base: Box::new(clone_query(base)),
            param: param.clone(),
            body: Box::new(clone_expr(body)),
        },
        QueryKind::Set { op, a, b } => QueryKind::Set {
            op: *op,
            a: Box::new(clone_query(a)),
            b: Box::new(clone_query(b)),
        },
    }
}

impl Clone for Expr {
    fn clone(&self) -> Self {
        clone_expr(self)
    }
}

impl Clone for ExprKind {
    fn clone(&self) -> Self {
        clone_expr_kind(self)
    }
}

impl Clone for QueryNode {
    fn clone(&self) -> Self {
        clone_query(self)
    }
}

impl Clone for QueryKind {
    fn clone(&self) -> Self {
        clone_query_kind(self)
    }
}

/// The name of the candidate inside lambda bodies (not an identifier, so it cannot clash).
pub const CANDIDATE: &str = "$c";

/// Relational operators with a lambda (feature 007).
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum FoldOp {
    Any,
    All,
    Sum,
    Min,
    Max,
    Unique,
}

impl FoldOp {
    pub fn as_str(self) -> &'static str {
        match self {
            FoldOp::Any => "any",
            FoldOp::All => "all",
            FoldOp::Sum => "sum",
            FoldOp::Min => "min",
            FoldOp::Max => "max",
            FoldOp::Unique => "unique",
        }
    }
}

/// Set algebra over two queries of the same entity type (feature 007).
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum SetOp {
    Union,
    Intersection,
    Difference,
}

impl SetOp {
    pub fn as_str(self) -> &'static str {
        match self {
            SetOp::Union => "union",
            SetOp::Intersection => "intersection",
            SetOp::Difference => "difference",
        }
    }
}

#[derive(Debug)]
pub enum QueryKind {
    /// Every existing entity of the type.
    Select,
    /// The members of `base` whose candidate satisfies `body` (`param` as in [`ExprKind::Fold`]).
    Where {
        base: Box<QueryNode>,
        param: String,
        body: Box<Expr>,
    },
    Set {
        op: SetOp,
        a: Box<QueryNode>,
        b: Box<QueryNode>,
    },
}

/// A query over one entity type: its membership is a pure predicate over a candidate, its
/// definition hash covers the type, the normalized predicate and the operations (feature 007).
#[derive(Debug)]
pub struct QueryNode {
    pub(crate) kind: QueryKind,
    pub(crate) entity: String,
    pub(crate) hash: Hash,
    pub(crate) loc: Loc,
}

impl QueryNode {
    pub(crate) fn new(kind: QueryKind, entity: String, loc: Loc) -> QueryNode {
        let hash = hash::query(&kind, &entity);
        QueryNode {
            kind,
            entity,
            hash,
            loc,
        }
    }

    pub fn kind(&self) -> &QueryKind {
        &self.kind
    }

    pub fn entity(&self) -> &str {
        &self.entity
    }

    /// The definition hash.
    pub fn hash(&self) -> &Hash {
        &self.hash
    }

    pub fn loc(&self) -> &Loc {
        &self.loc
    }
}

#[derive(Debug)]
pub struct Expr {
    pub(crate) kind: ExprKind,
    pub(crate) ty: Type,
    pub(crate) hash: Hash,
    /// Source metadata; never part of the hash.
    pub(crate) loc: Loc,
}

impl Expr {
    pub(crate) fn new(kind: ExprKind, ty: Type, loc: Loc) -> Expr {
        let hash = hash::expr(&kind, &ty);
        Expr {
            kind,
            ty,
            hash,
            loc,
        }
    }

    pub fn kind(&self) -> &ExprKind {
        &self.kind
    }

    pub fn ty(&self) -> &Type {
        &self.ty
    }

    pub fn hash(&self) -> &Hash {
        &self.hash
    }

    pub fn loc(&self) -> &Loc {
        &self.loc
    }
}

impl Expr {
    /// The direct subexpressions, including the lambda bodies of relational forms and of the
    /// queries they range over.
    pub fn children(&self) -> Vec<&Expr> {
        match &self.kind {
            ExprKind::Lit(_)
            | ExprKind::Field { .. }
            | ExprKind::Param(_)
            | ExprKind::DerivedRef { .. } => Vec::new(),
            ExprKind::Cmp(_, a, b) | ExprKind::Arith(_, a, b) | ExprKind::ValueOr(a, b) => {
                vec![a, b]
            }
            ExprKind::And(xs) | ExprKind::Or(xs) => xs.iter().collect(),
            ExprKind::Not(a)
            | ExprKind::In(a, _)
            | ExprKind::IsNone(a)
            | ExprKind::IsSome(a)
            | ExprKind::Some(a)
            | ExprKind::ToDecimal(a)
            | ExprKind::Wrap(a)
            | ExprKind::Unwrap(a)
            | ExprKind::Rescale { arg: a, .. }
            | ExprKind::Exists(a)
            | ExprKind::Referenced(a)
            | ExprKind::StrictUnwrap(a)
            | ExprKind::EnumMap { arg: a, .. } => vec![a],
            ExprKind::Count(q) => q.bodies(),
            ExprKind::Fold { query, body, .. } => {
                let mut out = query.bodies();
                out.push(body);
                out
            }
        }
    }
}

impl QueryNode {
    /// The lambda bodies of this query (its `where` predicates), outermost last.
    pub fn bodies(&self) -> Vec<&Expr> {
        match &self.kind {
            QueryKind::Select => Vec::new(),
            QueryKind::Where { base, body, .. } => {
                let mut out = base.bodies();
                out.push(body);
                out
            }
            QueryKind::Set { a, b, .. } => {
                let mut out = a.bodies();
                out.extend(b.bodies());
                out
            }
        }
    }
}
