"""Inspect the frozen helper106 LLBC without changing any declaration."""
import gzip
import hashlib
import json
import sys
from pathlib import Path


def walk(root):
    pending = [root]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            yield node
            pending.extend(reversed(list(node.values())))
        elif isinstance(node, list):
            pending.extend(reversed(node))


def name(declaration):
    return "::".join(
        element["Ident"][0]
        for element in declaration["item_meta"]["name"]
        if "Ident" in element
    )


def main(archive):
    with gzip.open(archive, "rb") as stream:
        raw = stream.read(1_010_114)
    digest = hashlib.sha256(raw).hexdigest()
    assert len(raw) == 1_010_113
    assert digest == "9143840dfecdc51caef03cf44467f4126bd05c2938ad294212bb6faa5cd15bcf"
    document = json.loads(raw)
    assert document["has_errors"] is False
    ir = document["translated"]
    functions = {f["def_id"]: f for f in ir["fun_decls"] if f is not None}
    trait_refs = {}
    for node in walk(ir):
        value = node.get("Value")
        if isinstance(value, list) and len(value) == 2:
            index, ref = value
            if isinstance(ref, dict) and {"kind", "trait_decl_ref"} <= ref.keys():
                trait_refs[index] = ref

    def trait_ref(ref):
        if "Value" in ref:
            return ref["Value"][1]
        return trait_refs[ref["Deduplicated"]]

    def calls(fid):
        result = []
        for node in walk(functions[fid]["body"]):
            kind = node.get("kind")
            if not isinstance(kind, dict) or "Call" not in kind:
                continue
            call = kind["Call"]["call"]["func"]["Regular"]
            result.append(call)
        return result

    def methods(impl_id):
        return {
            method["kind"]["TraitMethod"][1]: method["skip_binder"]["id"]
            for method in ir["trait_impls"][impl_id]["methods"]
            if method is not None
        }

    roots = [11, 12]
    assert [name(functions[i]) for i in roots] == [
        "behavior_core::decimal::ascii_decimal_unsigned",
        "behavior_core::decimal::ascii_decimal_parts",
    ]
    edges = {}
    for root in roots:
        edges[root] = [c["kind"]["Fun"] for c in calls(root)]
    [dispatch] = calls(24)
    ref, slot = dispatch["kind"]["Trait"]
    assert trait_ref(ref)["trait_decl_ref"]["id"] == 2 and slot == 4
    resolved_dispatch = []
    for root in roots:
        for i, call in enumerate(calls(root)):
            if call["kind"]["Fun"] != 24:
                continue
            [argument] = call["generics"]["trait_refs"]
            impl_id = trait_ref(argument["skip_binder"])["kind"]["TraitImpl"]["id"]
            resolved_dispatch.append(dict(
                caller=root, call_index=i, wrapper=24, implementation=impl_id,
                method_slot=slot, target=methods(impl_id)[slot],
            ))
    assert [row["target"] for row in resolved_dispatch] == [39, 138, 39]

    pending = [row["target"] for row in resolved_dispatch]
    while pending:
        fid = pending.pop()
        if fid not in edges:
            edges[fid] = [c["kind"]["Fun"] for c in calls(fid)]
            pending.extend(edges[fid])

    structured_library = {}
    for fid in [35, 134, 140]:
        body = functions[fid]["body"]
        structured_library[fid] = dict(
            raw_pointer_constructions=sum(isinstance(n.get("RawPtr"), dict)
                                          and "place" in n["RawPtr"] for n in walk(body)),
            ub_checks=sum(n.get("NullaryOp") == "UbChecks" for n in walk(body)),
        )

    print(json.dumps(dict(
        ir_sha256=digest,
        frozen_roots=roots,
        explicit_named_calls=edges,
        names={i: name(functions[i]) for i in sorted(set(edges) | {24})},
        slot_dispatch=resolved_dispatch,
        str_slice_index_methods={i: methods(i) for i in [10, 15, 21, 29]},
        operations_in_reached_bodies=structured_library,
        scope="Syntactic calls in retained bodies and the three resolved root call sites. "
              "Opaque callee effects, function operands, runtime branch reachability "
              "and whole-program reachability are outside this result.",
    ), indent=2) + "\n", end="")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
