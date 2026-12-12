"""Generate a direct admission JSON projection from the existing Wire declarations."""

from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Type:
    head: str
    args: tuple = ()

    def rust(self):
        if self.head == "tuple":
            return "(" + ", ".join(item.rust() for item in self.args) + ")"
        if self.args:
            return self.head + "<" + ", ".join(item.rust() for item in self.args) + ">"
        return self.head

    def symbol(self):
        name = self.head.rsplit("::", 1)[-1]
        if not self.args:
            return name.lower()
        return "_".join([name.lower(), *(item.symbol() for item in self.args)])

def split_items(text):
    pairs = {"<": ">", "(": ")", "{": "}"}
    closes = set(pairs.values())
    stack = []
    items = []
    start = 0
    for end, char in enumerate(text):
        if char in pairs:
            stack.append(pairs[char])
        elif char in closes:
            assert stack and stack.pop() == char, text
        elif char == "," and not stack:
            items.append(text[start:end].strip())
            start = end + 1
    assert not stack, text
    if text[start:].strip():
        items.append(text[start:].strip())
    assert all(items)
    return items

def parse_type(text):
    value = text.strip()
    if value.startswith("("):
        assert value.endswith(")"), value
        args = tuple(map(parse_type, split_items(value[1:-1])))
        assert len(args) == 2, value
        return Type("tuple", args)
    match = re.fullmatch(r"([A-Za-z_]\w*(?:::[A-Za-z_]\w*)*)(?:<(.*)>)?", value, re.S)
    assert match, value
    head, generics = match.groups()
    if generics is None:
        return Type(head)
    args = tuple(map(parse_type, split_items(generics)))
    assert (head, len(args)) in {("Box", 1), ("Option", 1), ("Vec", 1),
                                 ("std::collections::BTreeMap", 2)}, value
    if head.endswith("BTreeMap"):
        assert args[0] == Type("String")
    return Type(head, args)

def parse_fields(text):
    result = []
    for field in split_items(text):
        match = re.fullmatch(r"(?:pub\s+)?([A-Za-z_]\w*)\s*:\s*(.+)", field, re.S)
        assert match, field
        result.append((match[1], parse_type(match[2])))
    assert len({name for name, _ in result}) == len(result)
    return result

def declarations(source):
    stripped = re.sub(r"(?m)\s*//[^\n]*", "", source)
    result = {}
    pattern = r"(?m)^((?:#\[[^\n]+\]\n)+)pub (struct|enum) (W\w+) \{\n([\s\S]*?)^\}"
    for item in re.finditer(pattern, stripped):
        attrs, kind, name, body = item.groups()
        derive = re.fullmatch(r"#\[derive\(([^\n]*)\)\]\n", attrs)
        assert derive and name not in result and "Serialize" in derive[1].split(", ") and "#[" not in body, name
        if kind == "struct":
            result[name] = [(None, "record", parse_fields(body))]
            continue
        variants = []
        for row in split_items(body):
            match = re.fullmatch(r"([A-Za-z_]\w*)\s*([({])?\s*(.*?)", row, re.S)
            assert match, row
            tag, bracket, tail = match.groups()
            if bracket == "{":
                assert tail.endswith("}"), row
                variants.append((tag, "record", parse_fields(tail[:-1])))
            elif bracket == "(":
                assert tail.endswith(")"), row
                fields = [(f"item{index}", parse_type(field))
                          for index, field in enumerate(split_items(tail[:-1]))]
                variants.append((tag, "tuple", fields))
            else:
                assert not tail
                variants.append((tag, "unit", []))
        assert len({tag for tag, _, _ in variants}) == len(variants)
        result[name] = variants
    declared = set(re.findall(r"(?m)^pub (?:struct|enum) (W\w+) \{", stripped))
    assert set(result) == declared
    assert "WExpr" in result and "WExprKind" in result and "WModule" in result
    return result

def referenced(ty):
    return {ty.head}.union(*(referenced(item) for item in ty.args))

def projection(source):
    wire = declarations(source)
    dependencies = {name: set().union(*(referenced(ty) for _, _, fields in variants for _, ty in fields))
                    for name, variants in wire.items()}
    direct = {"WExpr"}
    while expanded := {name for name, refs in dependencies.items() if refs & direct} - direct:
        direct.update(expanded)
    assert "WModule" in direct and "WExprKind" in direct
    functions = {}
    pending = {Type("WModule")}

    def render(ty, accessor):
        if not referenced(ty) & direct:
            return f"serde_json::to_value({accessor})"
        if ty.head == "Box":
            return render(ty.args[0], f"{accessor}.as_ref()")
        pending.add(ty)
        return f"encode_{ty.symbol()}({accessor})"

    def record(fields, get):
        lines = [f'("{name}", {render(ty, get(name))}?)' for name, ty in fields]
        return "object(vec![" + ", ".join(lines) + "])"

    def item_body(ty):
        variants = wire[ty.head]
        if len(variants) == 1 and variants[0][0] is None:
            return "Ok(" + record(variants[0][2], lambda name: f"&source.{name}") + ")"
        arms = []
        for tag, style, fields in variants:
            names = ", ".join(name for name, _ in fields)
            prefix = f"{ty.head}::{tag}"
            if style == "record":
                arms.append(f'{prefix} {{ {names} }} => Ok(tagged("{tag}", {record(fields, str)})),')
            elif style == "tuple":
                assert len(fields) == 1
                name, value = fields[0]
                arms.append(f'{prefix}({name}) => Ok(tagged("{tag}", {render(value, name)}?)),')
            else:
                arms.append(f'{prefix} => Ok(Value::String("{tag}".into())),')
        return "match source {\n" + "\n".join(arms) + "\n}"

    def container_body(ty):
        if ty.head == "Option":
            return f"match source {{ Some(item) => {render(ty.args[0], 'item')}, None => Ok(Value::Null) }}"
        if ty.head == "tuple":
            slots = [render(item, f"&source.{index}") + "?" for index, item in enumerate(ty.args)]
            return "Ok(Value::Array(vec![" + ", ".join(slots) + "]))"
        if ty.head == "Vec":
            init, iterator, write, expr, variant = ("Vec::with_capacity(source.len())", "item",
                "output.push(value)", render(ty.args[0], "item"), "Array")
        else:
            assert ty.head == "std::collections::BTreeMap", ty
            init, iterator, write, expr, variant = ("Map::new()", "(name, item)",
                "output.insert(name.clone(), value)", render(ty.args[1], "item"), "Object")
        return f"""let mut output = {init};
let mut failure = None;
for {iterator} in source {{
    match {expr} {{
        Ok(value) => {{ {write}; }}
        Err(error) => {{ failure = Some(error); break; }}
    }}
}}
match failure {{ Some(error) => Err(error), None => Ok(Value::{variant}(output)) }}"""

    while pending:
        ty = min(pending, key=Type.rust)
        pending.remove(ty)
        if ty in functions:
            continue
        body = item_body(ty) if ty.head in wire else container_body(ty)
        functions[ty] = f"fn encode_{ty.symbol()}(source: &{ty.rust()}) -> J {{\n{body}\n}}"
    assert len({ty.symbol() for ty in functions}) == len(functions)
    preamble = """
/// Direct JSON projection generated for the admission proof experiment.
pub(crate) mod admission_json {
    use super::*;
    type J = Result<Value, serde_json::Error>;

    fn object(fields: Vec<(&str, Value)>) -> Value {
        let mut output = Map::new();
        for (key, value) in fields {
            output.insert(key.to_owned(), value);
        }
        Value::Object(output)
    }

    fn tagged(tag: &str, value: Value) -> Value {
        object(vec![(tag, value)])
    }

    pub(crate) fn module(source: &WModule) -> J {
        encode_wmodule(source)
    }
"""
    return preamble + "\n".join(functions.values()) + "\n}\n", {
        "generated_types": [ty.rust() for ty in functions],
        "recursive_wire_declarations": sorted(direct),
        "wire_shapes": {name: [[tag, kind, [[field, ty.rust()] for field, ty in fields]]
                               for tag, kind, fields in variants]
                        for name, variants in wire.items() if name in direct},
    }
