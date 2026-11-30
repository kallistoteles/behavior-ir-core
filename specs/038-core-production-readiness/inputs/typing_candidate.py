"""Owned whole-crate prototype; exact local changes, no production source write."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import guarded, read
F = R / "specs/038-core-production-readiness"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")

def once(source, before, after):
    if source.count(before) != 1: raise ValueError("TypingCandidateAnchor")
    return source.replace(before, after, 1)

def split_dispatch(s):
    start = s.index("pub fn type_of_op(sig:")
    tail = s[start:]
    marker = "    match sig {"
    body = tail[tail.index(marker)+len(marker):]
    if not body.endswith("    }\n}\n"): raise ValueError("TypingDispatchEnd")
    body = body[:-len("    }\n}\n")]
    choices = [
        ("OpSig::Cmp(CmpOp::Eq | CmpOp::Ne)", "type_equality", "", ""),
        ("OpSig::Cmp(_)", "type_ordering", "", ""),
        ("OpSig::Arith(ArithOp::Add | ArithOp::Sub)", "type_add_sub", "", ""),
        ("OpSig::Arith(ArithOp::Mul)", "type_multiply", "", ""),
        ("OpSig::Arith(ArithOp::Div)", "type_divide", "", ""),
        ("OpSig::And | OpSig::Or", "type_boolean", "", ""),
        ("OpSig::Not", "type_not", "", ""),
        ("OpSig::In { count }", "type_in", "count: &usize, ", "count, "),
        ("OpSig::IsNone | OpSig::IsSome", "type_presence", "", ""),
        ("OpSig::ValueOr", "type_default", "", ""),
        ("OpSig::Some", "type_some", "", ""),
        ("OpSig::ToDecimal", "type_to_decimal", "", ""),
        ("OpSig::Wrap(n)", "type_wrap", "n: &Arc<NominalInfo>, ", "n, "),
        ("OpSig::Unwrap", "type_unwrap", "", ""),
    ]
    positions = []
    for pattern, name, params, args in choices:
        prefix = "        " + pattern + " => "
        if body.count(prefix) != 1: raise ValueError("TypingDispatchArm")
        positions.append((body.index(prefix),prefix,pattern,name,params,args))
    if [x[0] for x in positions] != sorted(x[0] for x in positions): raise ValueError("TypingDispatchOrder")
    functions = []
    dispatch = []
    for index,(pos,prefix,pattern,name,params,args) in enumerate(positions):
        end = positions[index+1][0] if index+1 < len(positions) else len(body)
        expression = body[pos+len(prefix):end].rstrip()
        if expression.endswith(","): expression=expression[:-1]
        functions.append("fn "+name+"("+params+"operands: &[Type]) -> Typed {\n    use TypeCode::*;\n"+expression+"\n}\n")
        dispatch.append("        "+pattern+" => "+name+"("+args+"operands),")
    definition = "pub fn type_of_op(sig: &OpSig, operands: &[Type]) -> Typed {\n    if let Some(result) = exact_op(sig, operands) { return result; }\n    match sig {\n"+"\n".join(dispatch)+"\n    }\n}\n"
    return s[:start]+"\n".join(functions)+"\n"+definition

def transform(s):
    anchor = "fn promote(a: &Type, b: &Type) -> Vec<Conv> {"
    helpers = """fn numeric_conv(t: &Type) -> Conv {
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

"""
    s = once(s, anchor, helpers + anchor)
    s = once(s, """    let c = |t: &Type| {
        if *t == Type::Int {
            Conv::ToDecimal
        } else {
            Conv::Keep
        }
    };
""", "")
    s = once(s, "vec![c(a), c(b)]", "vec![numeric_conv(a), numeric_conv(b)]")
    start = s.index("fn exact_op(sig:")
    end = s.index("\nfn exact_op_inner(", start)
    replacement = """fn exact_op(sig: &OpSig, operands: &[Type]) -> Option<Typed> {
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
"""
    s = s[:start] + replacement + s[end:]
    start = s.index("fn exact_op_inner(")
    end = s.index("\n/// The result type", start)
    body = s[start:end]
    body = once(body, """    let keep2 = || vec![Conv::Keep, Conv::Keep];
    let exact_of = |n: &Arc<NominalInfo>| Type::Exact(Unit::Nominal(n.clone()));
    let ratio = || Type::Exact(Unit::Dimensionless);
    let any_exact = operands.iter().any(|t| matches!(t, Type::Exact(_)));
""", """    let mut any_exact = false;
    let mut index = 0;
    while let Some(t) = operands.get(index) {
        if matches!(t, Type::Exact(_)) { any_exact = true; break; }
        index += 1;
    }
""")
    body = once(body, """    let cmp_engaged = any_exact
        || operands
            .iter()
            .any(|t| matches!(kind(t), K::Unit(n, _) if n.scale.is_some()));
""", """    let mut cmp_engaged = any_exact;
    if !cmp_engaged {
        let mut index = 0;
        while let Some(t) = operands.get(index) {
            if matches!(kind(t), K::Unit(n, _) if n.scale.is_some()) {
                cmp_engaged = true;
                break;
            }
            index += 1;
        }
    }
""")
    body = once(body, """    let arith_engaged = operands
        .iter()
        .any(|t| *t == Type::Decimal || matches!(kind(t), K::Ratio | K::Unit(..)));
""", """    let mut arith_engaged = false;
    let mut index = 0;
    while let Some(t) = operands.get(index) {
        if *t == Type::Decimal || matches!(kind(t), K::Ratio | K::Unit(..)) {
            arith_engaged = true;
            break;
        }
        index += 1;
    }
""")
    body = body.replace("keep2()", "keep_two()").replace("ratio()", "dimensionless()")
    body = once(body, "match (sig, operands) {", "match (sig, arity(operands)) {")
    for before, after in [
        ("[a, b]", "Arity::Two(a, b)"),
        ("[a]", "Arity::One(a)"),
        ("[Type::Exact(Unit::Dimensionless)]", "Arity::One(Type::Exact(Unit::Dimensionless))"),
        ("[Type::Exact(_)]", "Arity::One(Type::Exact(_))"),
        ("[_, Type::Exact(_)]", "Arity::Two(_, Type::Exact(_))"),
    ]:
        body = body.replace(before, after)
    s = s[:start] + body + s[end:]
    s = once(s, """    let two = || match operands {
        [a, b] => Ok((a, b)),
        _ => Err(TypeMismatch),
    };
    let one = || match operands {
        [a] => Ok(a),
        _ => Err(TypeMismatch),
    };
""", "")
    s = s.replace("two()?", "two_operands(operands)?").replace("one()?", "one_operand(operands)?")
    s = once(s, "operands.iter().all(|t| *t == Type::Bool)", "all_bool(operands)")
    classifiers = """fn comparison_fixed(t: &Type) -> bool {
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

"""
    s = once(s, "fn exact_op_inner(", classifiers + "fn exact_op_inner(")
    s = once(s, "if matches!(kind(t), K::Unit(n, _) if n.scale.is_some()) {", "if comparison_fixed(t) {")
    s = once(s, "if *t == Type::Decimal || matches!(kind(t), K::Ratio | K::Unit(..)) {", "if arithmetic_engaged(t) {")
    s = once(s, "if matches!(kind(a), K::Num) { a } else { b }", "if a.is_numeric() { a } else { b }")
    s = once(s, "#[derive(Debug, Clone, PartialEq, Eq)]\npub enum Type {",
        "#[derive(Debug, PartialEq, Eq)]\npub enum Type {")
    clone = """impl Clone for Type {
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

"""
    s = once(s, "impl Type {", clone + "impl Type {")
    s = once(s, "pub enum Prim {\n    Bool,",
        'pub enum Prim {\n    #[cfg_attr(core038_analysis, aeneas::rename("PrimBool"))]\n    Bool,')
    s = once(s, "pub enum Type {\n    Bool,",
        'pub enum Type {\n    #[cfg_attr(core038_analysis, aeneas::rename("BoolType"))]\n    Bool,')
    s = once(s, "pub enum Unit {",
        '#[cfg_attr(core038_analysis, aeneas::rename("QuantityUnit"))]\npub enum Unit {')
    return split_dispatch(s)

def ignore_nominal_scale(source):
    source = once(source, "#[derive(Debug, Clone, PartialEq, Eq)]\npub struct NominalInfo {",
        "#[derive(Debug, Clone, Eq)]\npub struct NominalInfo {")
    return once(source, "impl NominalInfo {", """impl PartialEq for NominalInfo {
    fn eq(&self, other: &Self) -> bool {
        self.ops == other.ops && self.name == other.name &&
            self.underlying == other.underlying && self.hash == other.hash
    }
}

impl NominalInfo {""")

def main():
    name = sys.argv[1]
    if not name.isalnum(): raise ValueError("TypingCandidateName")
    case = sys.argv[2] if len(sys.argv)>2 else "baseline"
    if case not in ["baseline","allow-nested-option","benign-comment","wrong-conversion","ignore-nominal-scale","wrong-order-mask","wrong-integer-classifier","wrong-unary-arity","wrong-some-dispatch"]: raise ValueError("TypingCandidateControl")
    project = guarded(P / name)
    project.mkdir(exist_ok=False)
    config = json.loads(read(F / "inputs/typing-extraction.json"))
    original = read(R / config["owner"]["path"])
    if hashlib.sha256(original).hexdigest() != config["owner"]["sha256"]:
        raise ValueError("TypingOwnerChanged")
    files = subprocess.check_output(["/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git", "ls-files", "-z", "--", "crates/behavior-core/src", "crates/behavior-core/Cargo.toml", "Cargo.toml", "Cargo.lock"], cwd=R).decode().split("\0")
    bindings = []
    for rel in sorted(x for x in files if x):
        src = read(guarded(R / rel)); target = guarded(project / rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        copied = src
        if rel == "Cargo.toml":
            text = src.decode(); start = text.index("members = ["); end = text.index("]", start)+1
            copied = (text[:start] + 'members = ["crates/behavior-core"]' + text[end:]).encode()
        if rel == config["owner"]["path"]:
            selected = transform(src.decode())
            if case == "allow-nested-option":
                selected = once(selected,
                    "Type::Option(inner) if matches!(**inner, Type::Option(_)) => Err(TypeCode::NestedOption),",
                    "Type::Option(inner) if matches!(**inner, Type::Option(_)) => Ok(()),")
            if case == "wrong-some-dispatch":
                selected = once(selected, "fn exact_op(sig: &OpSig, operands: &[Type]) -> Option<Typed> {\n",
                    "fn exact_op(sig: &OpSig, operands: &[Type]) -> Option<Typed> {\n    if matches!(sig, OpSig::Some) { return None; }\n")
            if case == "wrong-unary-arity":
                selected = once(selected, "if operands.len() != 1 { return Err(TypeCode::TypeMismatch); }",
                    "if operands.len() > 2 { return Err(TypeCode::TypeMismatch); }")
            if case == "wrong-integer-classifier":
                selected = once(selected, "matches!(self, Type::Int | Type::Decimal)", "matches!(self, Type::Decimal)")
            if case == "wrong-order-mask":
                selected = once(selected, "pub const ORDER: u8 = 1;", "pub const ORDER: u8 = 2;")
            if case == "ignore-nominal-scale": selected = ignore_nominal_scale(selected)
            if case == "wrong-conversion":
                selected = once(selected, "(Type::Decimal, Type::Int) => Some(Conv::ToDecimal),",
                    "(Type::Decimal, Type::Int) => Some(Conv::Keep),")
            if case == "benign-comment": selected += "\n// Benign source-control comment; no Rust code or metadata changed.\n"
            copied = selected.encode()
        if rel == "crates/behavior-core/src/lib.rs":
            copied = (b"#![cfg_attr(core038_analysis, feature(register_tool))]\n"
                b"#![cfg_attr(core038_analysis, register_tool(aeneas))]\n" + src)
        target.write_bytes(copied)
        bindings.append({"path":rel,"original_sha256":hashlib.sha256(src).hexdigest(),
            "candidate_sha256":hashlib.sha256(copied).hexdigest(),"changed":src!=copied})
    subject = {"format":"core038.typing-candidate-subject.v1", "case":case,"scope":"Isolated whole crate; production source unchanged. Not native correspondence.",
        "files":bindings,"transformation_source_sha256":hashlib.sha256(read(Path(__file__))).hexdigest()}
    guarded(project / "candidate-subject.json").write_text(json.dumps(subject,sort_keys=True)+"\n")
    print(json.dumps({"project":str(project),"files":len(bindings),"changed":[x["path"] for x in bindings if x["changed"]]}))

if __name__ == "__main__": main()
