"""Exact private admission-JSON specialization; public serialization remains byte-identical."""
import re

WIRE='crates/behavior-core/src/wire.rs'
ADMIT='crates/behavior-core/src/admit/mod.rs'

# Each destructuring pattern is exhaustive. A future field must be represented
# here, rather than silently disappearing from the admission length check.
STRUCTS=[
 ('module','WModule',[
  ('profile','serde_json::to_value(profile)?'),('commands','serde_json::to_value(commands)?'),
  ('enums','serde_json::to_value(enums)?'),('nominals','serde_json::to_value(nominals)?'),
  ('entities','serde_json::to_value(entities)?'),('derived','deriveds(derived)?'),
  ('invariants','invariants_value(invariants)?'),('global_invariants','globals(global_invariants)?'),
  ('constraints','constraints_value(constraints)?'),('actions','actions_value(actions)?'),('reads','reads_value(reads)?')]),
 ('derived','WDerived',[
  ('name','serde_json::to_value(name)?'),('kind','serde_json::to_value(kind)?'),('params','serde_json::to_value(params)?'),
  ('body','expr(body)?'),('declared','serde_json::to_value(declared)?'),('loc','serde_json::to_value(loc)?')]),
 ('invariant','WInvariant',[
  ('name','serde_json::to_value(name)?'),('entity','serde_json::to_value(entity)?'),('param','serde_json::to_value(param)?'),
  ('body','expr(body)?'),('loc','serde_json::to_value(loc)?')]),
 ('global','WGlobalInvariant',[
  ('name','serde_json::to_value(name)?'),('body','expr(body)?'),('loc','serde_json::to_value(loc)?')]),
 ('constraint','WConstraint',[
  ('name','serde_json::to_value(name)?'),('entity','serde_json::to_value(entity)?'),('param','serde_json::to_value(param)?'),
  ('body','expr(body)?'),('loc','serde_json::to_value(loc)?')]),
 ('condition','WCond',[('expr','expr_value(expr)?'),('loc','serde_json::to_value(loc)?')]),
 ('effect','WEffect',[
  ('param','serde_json::to_value(param)?'),('field','serde_json::to_value(field)?'),('value','expr(value)?'),('loc','serde_json::to_value(loc)?')]),
 ('action','WAction',[
  ('name','serde_json::to_value(name)?'),('params','serde_json::to_value(params)?'),('preconditions','conditions(preconditions)?'),
  ('effects','effects_value(effects)?'),('lifecycle','lifecycles(lifecycle)?'),('command_effects','emissions(command_effects)?'),
  ('postconditions','conditions(postconditions)?'),('loc','serde_json::to_value(loc)?')]),
 ('emission','WCommandEmission',[
  ('command','serde_json::to_value(command)?'),('when','optional_expr(when)?'),('payload','payload_value(payload)?'),('loc','serde_json::to_value(loc)?')]),
 ('read','WRead',[
  ('name','serde_json::to_value(name)?'),('params','serde_json::to_value(params)?'),('body','read_body(body)?'),('loc','serde_json::to_value(loc)?')]),
 ('expr','WExpr',[('kind','expr_kind(kind)?'),('loc','serde_json::to_value(loc)?')]),
]

ARRAYS=[('exprs','WExpr','expr'),('deriveds','WDerived','derived'),('invariants_value','WInvariant','invariant'),
 ('globals','WGlobalInvariant','global'),('constraints_value','WConstraint','constraint'),('actions_value','WAction','action'),
 ('reads_value','WRead','read'),('conditions','WCond','condition'),('effects_value','WEffect','effect'),
 ('lifecycles','WLifecycle','lifecycle'),('emissions','WCommandEmission','emission'),('field_values','(String, WExpr)','field_value')]

CORE='''
/// Admission's complete serde-JSON value, with direct expression recursion.
/// Public Serialize implementations remain unchanged. No length check is omitted.
pub(crate) mod admission_json {
    use super::*;
    type J = Result<Value, serde_json::Error>;

    fn object(fields: Vec<(&str, Value)>) -> Value {
        let mut output = Map::new();
        for (key, value) in fields { output.insert(key.to_owned(), value); }
        Value::Object(output)
    }

    fn tagged(tag: &str, value: Value) -> Value { object(vec![(tag, value)]) }

    fn optional_expr(source: &Option<WExpr>) -> J {
        match source { None => Ok(Value::Null), Some(value) => expr(value) }
    }

    fn expr_value(source: &WExpr) -> J { expr(source) }

    fn field_value(source: &(String, WExpr)) -> J {
        let (name, value) = source;
        Ok(Value::Array(vec![serde_json::to_value(name)?, expr(value)?]))
    }

    fn payload_value(source: &std::collections::BTreeMap<String, WExpr>) -> J {
        let mut output = Map::new();
        let mut failure = None;
        for (name, value) in source {
            let key = name.clone();
            match expr(value) {
                Ok(value) => { output.insert(key, value); }
                Err(error) => { failure = Some(error); break; }
            }
        }
        match failure { Some(error) => Err(error), None => Ok(Value::Object(output)) }
    }

    fn expr_kind(source: &WExprKind) -> J {
        let (tag, value) = match source {
            WExprKind::Lit { ty, value } => ("Lit", object(vec![
                ("ty", serde_json::to_value(ty)?), ("value", serde_json::to_value(value)?)])),
            WExprKind::Field { param, field } => ("Field", object(vec![
                ("param", serde_json::to_value(param)?), ("field", serde_json::to_value(field)?)])),
            WExprKind::Param(param) => ("Param", serde_json::to_value(param)?),
            WExprKind::Derived { name, args } => ("Derived", object(vec![
                ("name", serde_json::to_value(name)?), ("args", serde_json::to_value(args)?)])),
            WExprKind::Op { op, args } => ("Op", object(vec![
                ("op", serde_json::to_value(op)?), ("args", exprs(args)?)])),
            WExprKind::In { arg, values } => ("In", object(vec![
                ("arg", expr(arg)?), ("values", serde_json::to_value(values)?)])),
            WExprKind::Wrap { nominal, arg } => ("Wrap", object(vec![
                ("nominal", serde_json::to_value(nominal)?), ("arg", expr(arg)?)])),
            WExprKind::Rescale { nominal, rounding, arg } => ("Rescale", object(vec![
                ("nominal", serde_json::to_value(nominal)?), ("rounding", serde_json::to_value(rounding)?), ("arg", expr(arg)?)])),
            WExprKind::Select { entity } => ("Select", object(vec![("entity", serde_json::to_value(entity)?)])),
            WExprKind::Lambda { op, query, param, body } => ("Lambda", object(vec![
                ("op", serde_json::to_value(op)?), ("query", expr(query)?),
                ("param", serde_json::to_value(param)?), ("body", expr(body)?)])),
            WExprKind::StrictUnwrap(arg) => ("StrictUnwrap", expr(arg)?),
            WExprKind::EnumMap { arg, to, mapping, strict } => ("EnumMap", object(vec![
                ("arg", expr(arg)?), ("to", serde_json::to_value(to)?),
                ("mapping", serde_json::to_value(mapping)?), ("strict", serde_json::to_value(strict)?)])),
        };
        Ok(tagged(tag, value))
    }

    fn read_body(source: &WReadBody) -> J {
        let (tag, value) = match source {
            WReadBody::Value(value) => ("Value", expr(value)?),
            WReadBody::Project { over, param, items } => ("Project", object(vec![
                ("over", expr(over)?), ("param", serde_json::to_value(param)?), ("items", serde_json::to_value(items)?)])),
        };
        Ok(tagged(tag, value))
    }

    fn lifecycle(source: &WLifecycle) -> J {
        let (tag, value) = match source {
            WLifecycle::Create { entity, id, fields, loc } => ("Create", object(vec![
                ("entity", serde_json::to_value(entity)?), ("id", expr(id)?),
                ("fields", field_values(fields)?), ("loc", serde_json::to_value(loc)?)])),
            WLifecycle::Remove { param, loc } => ("Remove", object(vec![
                ("param", serde_json::to_value(param)?), ("loc", serde_json::to_value(loc)?)])),
        };
        Ok(tagged(tag, value))
    }
'''

def validate_schema(wire):
    for _,ty,fields in STRUCTS:
        match=re.search(r'^pub struct '+ty+r' \{(.*?)^\}',wire,re.M|re.S)
        if match is None or re.findall(r'^    pub (\w+):',match[1],re.M)!=[name for name,_ in fields]:
            raise ValueError('AdmissionJsonSchema:'+ty)

def render():
    output=CORE
    for function,ty,fields in STRUCTS:
        visible='pub(crate) ' if function=='module' else ''
        output+='\n    '+visible+'fn '+function+'(source: &'+ty+') -> J {\n'
        output+='        let '+ty+' { '+', '.join(name for name,_ in fields)+' } = source;\n'
        output+='        Ok(object(vec![\n'+''.join('            ("'+name+'", '+value+'),\n' for name,value in fields)+'        ]))\n    }\n'
    for function,ty,convert in ARRAYS:
        output+='\n    fn '+function+'(source: &['+ty+']) -> J {\n'
        output+='''        let mut output = Vec::with_capacity(source.len());
        let mut failure = None;
        for item in source {
            match '''+convert+'''(item) {
                Ok(value) => output.push(value),
                Err(error) => { failure = Some(error); break; }
            }
        }
        match failure { Some(error) => Err(error), None => Ok(Value::Array(output)) }
    }
'''
    return output+'}\n'

def reshape(files):
    if set(files)!={WIRE,ADMIT}:raise ValueError('AdmissionJsonSourceDomain')
    validate_schema(files[WIRE])
    if 'mod admission_json' in files[WIRE]:raise ValueError('AdmissionJsonAlreadyPresent')
    before='        let raw = serde_json::to_value(w).map_err(|e| {'
    after='        let raw = wire::admission_json::module(w).map_err(|e| {'
    if files[ADMIT].count(before)!=1:raise ValueError('AdmissionJsonSourceFrame')
    # Anchor to the complete existing suffix, so inverse framing is nonempty
    # and preserves every public serializer and earlier helper byte.
    anchor=files[WIRE][-512:]
    if len(anchor)!=512 or files[WIRE].count(anchor)!=1:raise ValueError('AdmissionJsonWireAnchor')
    patches=[dict(path=WIRE,before=anchor,after=anchor+render()),dict(path=ADMIT,before=before,after=after)]
    changed=dict(files)
    for patch in patches:changed[patch['path']]=changed[patch['path']].replace(patch['before'],patch['after'],1)
    return changed,patches
