"""Direct private clone recursion; no change to the public Clone surface or stored fields."""
WIRE = 'crates/behavior-core/src/wire.rs'
SEMANTIC = 'crates/behavior-core/src/semantic/expr.rs'

WIRE_WORKERS = '''// Direct clone workers keep recursive calls independent of Clone trait dictionaries.
pub(crate) fn clone_wexpr(source: &WExpr) -> WExpr {
    WExpr { kind: clone_wexpr_kind(&source.kind), loc: source.loc.clone() }
}

fn clone_wexprs(source: &[WExpr]) -> Vec<WExpr> {
    let mut result = Vec::with_capacity(source.len());
    for item in source { result.push(clone_wexpr(item)); }
    result
}

fn clone_wexpr_kind(source: &WExprKind) -> WExprKind {
    match source {
        WExprKind::Lit { ty, value } => WExprKind::Lit { ty: ty.clone(), value: value.clone() },
        WExprKind::Field { param, field } => WExprKind::Field { param: param.clone(), field: field.clone() },
        WExprKind::Param(param) => WExprKind::Param(param.clone()),
        WExprKind::Derived { name, args } => WExprKind::Derived { name: name.clone(), args: args.clone() },
        WExprKind::Op { op, args } => WExprKind::Op { op: *op, args: clone_wexprs(args) },
        WExprKind::In { arg, values } => WExprKind::In { arg: Box::new(clone_wexpr(arg)), values: values.clone() },
        WExprKind::Wrap { nominal, arg } => WExprKind::Wrap { nominal: nominal.clone(), arg: Box::new(clone_wexpr(arg)) },
        WExprKind::Rescale { nominal, rounding, arg } => WExprKind::Rescale { nominal: nominal.clone(), rounding: rounding.clone(), arg: Box::new(clone_wexpr(arg)) },
        WExprKind::Select { entity } => WExprKind::Select { entity: entity.clone() },
        WExprKind::Lambda { op, query, param, body } => WExprKind::Lambda { op: *op, query: Box::new(clone_wexpr(query)), param: param.clone(), body: Box::new(clone_wexpr(body)) },
        WExprKind::StrictUnwrap(arg) => WExprKind::StrictUnwrap(Box::new(clone_wexpr(arg))),
        WExprKind::EnumMap { arg, to, mapping, strict } => WExprKind::EnumMap { arg: Box::new(clone_wexpr(arg)), to: to.clone(), mapping: mapping.clone(), strict: *strict },
    }
}

impl Clone for WExpr {
    fn clone(&self) -> Self { clone_wexpr(self) }
}

impl Clone for WExprKind {
    fn clone(&self) -> Self { clone_wexpr_kind(self) }
}

'''

SEMANTIC_WORKERS = '''// Direct clone workers copy stored hashes and metadata without reconstruction.
pub(crate) fn clone_expr(source: &Expr) -> Expr {
    Expr { kind: clone_expr_kind(&source.kind), ty: source.ty.clone(), hash: source.hash, loc: source.loc.clone() }
}

pub(crate) fn clone_query(source: &QueryNode) -> QueryNode {
    QueryNode { kind: clone_query_kind(&source.kind), entity: source.entity.clone(), hash: source.hash, loc: source.loc.clone() }
}

fn clone_exprs(source: &[Expr]) -> Vec<Expr> {
    let mut result = Vec::with_capacity(source.len());
    for item in source { result.push(clone_expr(item)); }
    result
}

fn clone_expr_kind(source: &ExprKind) -> ExprKind {
    match source {
        ExprKind::Lit(value) => ExprKind::Lit(value.clone()),
        ExprKind::Field { param, field } => ExprKind::Field { param: param.clone(), field: field.clone() },
        ExprKind::Param(param) => ExprKind::Param(param.clone()),
        ExprKind::DerivedRef { name, target, args } => ExprKind::DerivedRef { name: name.clone(), target: *target, args: args.clone() },
        ExprKind::Cmp(op, a, b) => ExprKind::Cmp(*op, Box::new(clone_expr(a)), Box::new(clone_expr(b))),
        ExprKind::Arith(op, a, b) => ExprKind::Arith(*op, Box::new(clone_expr(a)), Box::new(clone_expr(b))),
        ExprKind::And(items) => ExprKind::And(clone_exprs(items)),
        ExprKind::Or(items) => ExprKind::Or(clone_exprs(items)),
        ExprKind::Not(arg) => ExprKind::Not(Box::new(clone_expr(arg))),
        ExprKind::In(arg, values) => ExprKind::In(Box::new(clone_expr(arg)), values.clone()),
        ExprKind::IsNone(arg) => ExprKind::IsNone(Box::new(clone_expr(arg))),
        ExprKind::IsSome(arg) => ExprKind::IsSome(Box::new(clone_expr(arg))),
        ExprKind::ValueOr(a, b) => ExprKind::ValueOr(Box::new(clone_expr(a)), Box::new(clone_expr(b))),
        ExprKind::Some(arg) => ExprKind::Some(Box::new(clone_expr(arg))),
        ExprKind::ToDecimal(arg) => ExprKind::ToDecimal(Box::new(clone_expr(arg))),
        ExprKind::Wrap(arg) => ExprKind::Wrap(Box::new(clone_expr(arg))),
        ExprKind::Unwrap(arg) => ExprKind::Unwrap(Box::new(clone_expr(arg))),
        ExprKind::Rescale { arg, rounding } => ExprKind::Rescale { arg: Box::new(clone_expr(arg)), rounding: *rounding },
        ExprKind::Exists(arg) => ExprKind::Exists(Box::new(clone_expr(arg))),
        ExprKind::Referenced(arg) => ExprKind::Referenced(Box::new(clone_expr(arg))),
        ExprKind::Count(query) => ExprKind::Count(Box::new(clone_query(query))),
        ExprKind::Fold { op, query, param, body } => ExprKind::Fold { op: *op, query: Box::new(clone_query(query)), param: param.clone(), body: Box::new(clone_expr(body)) },
        ExprKind::StrictUnwrap(arg) => ExprKind::StrictUnwrap(Box::new(clone_expr(arg))),
        ExprKind::EnumMap { arg, mapping, strict } => ExprKind::EnumMap { arg: Box::new(clone_expr(arg)), mapping: mapping.clone(), strict: *strict },
    }
}

fn clone_query_kind(source: &QueryKind) -> QueryKind {
    match source {
        QueryKind::Select => QueryKind::Select,
        QueryKind::Where { base, param, body } => QueryKind::Where { base: Box::new(clone_query(base)), param: param.clone(), body: Box::new(clone_expr(body)) },
        QueryKind::Set { op, a, b } => QueryKind::Set { op: *op, a: Box::new(clone_query(a)), b: Box::new(clone_query(b)) },
    }
}

impl Clone for Expr {
    fn clone(&self) -> Self { clone_expr(self) }
}

impl Clone for ExprKind {
    fn clone(&self) -> Self { clone_expr_kind(self) }
}

impl Clone for QueryNode {
    fn clone(&self) -> Self { clone_query(self) }
}

impl Clone for QueryKind {
    fn clone(&self) -> Self { clone_query_kind(self) }
}

'''

def reshape(files):
    if set(files) != {WIRE, SEMANTIC}:
        raise ValueError('CloneSourceDomain')
    frames=[]
    for name in ['WExprKind','WExpr']:
        kind='enum' if name=='WExprKind' else 'struct'
        frames.append((WIRE, '#[derive(Debug, Clone, Serialize)]\npub '+kind+' '+name+' {',
                       '#[derive(Debug, Serialize)]\npub '+kind+' '+name+' {'))
    for name in ['ExprKind','QueryKind','QueryNode','Expr']:
        kind='enum' if name.endswith('Kind') else 'struct'
        frames.append((SEMANTIC, '#[derive(Debug, Clone)]\npub '+kind+' '+name+' {',
                       '#[derive(Debug)]\npub '+kind+' '+name+' {'))
    wire_anchor='/// A failed decode: either a structural problem or an unsupported format version.\n'
    semantic_anchor='/// The name of the candidate inside lambda bodies (not an identifier, so it cannot clash).\n'
    frames.extend([(WIRE,wire_anchor,WIRE_WORKERS+wire_anchor),
                   (SEMANTIC,semantic_anchor,SEMANTIC_WORKERS+semantic_anchor)])
    result=dict(files);patches=[]
    for path,before,after in frames:
        if result[path].count(before)!=1 or after in result[path]:
            raise ValueError('CloneSourceFrame')
        result[path]=result[path].replace(before,after,1)
        patches.append(dict(path=path,before=before,after=after))
    return result,patches
