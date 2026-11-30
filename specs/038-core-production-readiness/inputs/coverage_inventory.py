"""Source/schema inventory. This does not execute Core or establish proof coverage."""
import hashlib
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import guarded, read

F = R / "specs/038-core-production-readiness"
TOOL = Path("/var/tmp/behavior-ir-core036-v2/w039/target/inventory/debug/core038-source-inventory")


def reference(path):
    data = read(guarded(path))
    if len(data) > 4 * 1024**2:
        raise ValueError("SourceLimit")
    return {"path": str(path.relative_to(R)), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def pointer(value):
    return value.replace("~", "~0").replace("/", "~1")


def schema_sites(value, where=""):
    result = []
    if isinstance(value, dict):
        result.append({"pointer": where, "keys": sorted(value),
            "keywords": {k: v for k, v in value.items() if not isinstance(v, (dict, list))
                or (isinstance(v, list) and all(not isinstance(x, (dict, list)) for x in v))},
            "array_lengths": {k: len(v) for k, v in value.items() if isinstance(v, list)},
            "properties": sorted(value.get("properties", {})),
            "pattern_properties": sorted(value.get("patternProperties", {}))})
        for key, child in value.items():
            result.extend(schema_sites(child, where + "/" + pointer(key)))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            result.extend(schema_sites(child, where + "/" + str(index)))
    return result


def inspect_sources(packet):
    tool = guarded(TOOL)
    # Executable identity is explicitly bounded/streamed, not a raised receipt limit.
    if tool.stat().st_size > 512 * 1024**2:
        raise ValueError("ToolBinaryLimit")
    digest = hashlib.sha256()
    with tool.open("rb") as source:
        for block in iter(lambda: source.read(65536), b""):
            digest.update(block)
    encoded = json.dumps(packet).encode()
    if len(encoded) > 32 * 1024**2:
        raise ValueError("InventoryPacketLimit")
    response = subprocess.run([str(tool)], input=encoded, capture_output=True, check=True)
    if len(response.stdout) > 32 * 1024**2:
        raise ValueError("InventoryResponseLimit")
    return json.loads(response.stdout), digest.hexdigest()


def collect():
    config = json.loads(read(guarded(F / "inputs/coverage-inputs.json")))
    packet = [{"path": p, "source": read(guarded(R / p)).decode()} for p in config["rust_sources"]]
    catalogs, tool_sha = inspect_sources(packet)
    if [item["path"] for item in catalogs] != config["rust_sources"]:
        raise ValueError("SourceInventoryGap")
    bindings = [reference(R / p) for p in config["rust_sources"]]
    families = config["families"]
    enums = []
    for catalog in catalogs:
        members = [family for family in families if any(catalog["path"].startswith(p) for p in family["sources"])]
        if not members:
            raise ValueError("UnmappedSource: " + catalog["path"])
        roots = sorted({root for family in members for root in family["required_correspondence"]})
        catalog["family_ids"] = [family["id"] for family in members]
        catalog["required_correspondence"] = roots
        catalog["native_correspondence"] = "open"
        for declaration in catalog["declarations"]:
            if declaration["kind"] == "enum":
                enums.append({"enum": declaration["name"], "source": catalog["path"],
                    "line": declaration["location"]["line"], "variants": declaration["variants"],
                    "required_correspondence": roots, "native_correspondence": "open"})
    current_enums = {(e["source"], e["enum"]): [v["name"] for v in e["variants"]] for e in enums}
    for expected in config["reviewed_enum_variants"]:
        if current_enums.get((expected["source"], expected["enum"])) != expected["variants"]:
            raise ValueError("ReviewedEnumScopeChanged: " + expected["enum"])
    wire = next(c for c in catalogs if c["path"].endswith("/wire.rs") and "/migration/" not in c["path"])
    constants = {d["name"]: d["literal_structure"] for d in wire["declarations"] if d["kind"] == "constant"}
    dispatch = constants["MODULE_DECODERS"]["array"]
    accepted = [constants[row["tuple"][0]["path"]]["string"] for row in dispatch]
    if accepted != ["0.4", "0.5", "0.6", "0.7", "0.8"]:
        raise ValueError("ModuleVersionScopeChanged")
    def integer_constant(path, name):
        catalog = next(c for c in catalogs if c["path"] == path)
        declaration = next(d for d in catalog["declarations"] if d["name"] == name and d["kind"] == "constant")
        return int(declaration["literal_structure"]["integer"])
    max_digits = integer_constant("crates/behavior-core/src/decimal.rs", "MAX_DIGITS")
    max_bits = integer_constant("crates/behavior-core/src/exact.rs", "MAX_BITS")
    if (max_digits, max_bits) != (28, 511):
        raise ValueError("NumericScopeChanged")
    schemas = [{**reference(R / p), "document": json.loads(read(guarded(R / p))),
        "sites": schema_sites(json.loads(read(guarded(R / p))))}
        for p in config["json_schemas"]]
    links = sorted({p for family in families for p in family["test_candidates"] + family["contracts"]})
    for path in links:
        reference(R / path)
    declarations = [d for c in catalogs for d in c["declarations"]]
    summary = {
        "rust_source_files": len(catalogs), "schemas": len(schemas),
        "declarations": len(declarations), "enums": len(enums),
        "variants": sum(len(e["variants"]) for e in enums),
        "fields": sum(len(d.get("fields", [])) + sum(len(v["fields"]) for v in d.get("variants", [])) for d in declarations),
        "callables": sum(len(c["callables"]) for c in catalogs),
        "uppercase_literal_sites": sum(len(c["uppercase_literal_sites"]) for c in catalogs),
        "schema_sites": sum(len(s["sites"]) for s in schemas), "families": len(families),
    }
    return {"format": "core038.source-coverage-inventory.v2", "summary": summary,
        "accepted_module_formats": accepted, "module_decoder_table": dispatch,
        "source_files": bindings, "catalogs": catalogs, "enums": enums, "schemas": schemas,
        "families": families, "linked_sources": [reference(R / p) for p in links],
        "observations": [{"name": name, "contract": "specs/036-core-transition-feasibility/contracts/correctness.md",
            "native_correspondence": "open", "complete_comparison": "not_established_by_inventory"}
            for name in config["required_observations"]],
        "numeric_contract": {"integer": "checked i64; first intermediate error retained", "decimal_significant_digits": max_digits,
            "exact_reduced_numerator_denominator_max_bits": max_bits,
            "exact_domain": "Reduced rational with positive denominator; abs(numerator) and denominator are below 2^511",
            "rounding_modes": ["half_even", "half_up", "down", "up", "floor", "ceiling"],
            "source_correspondence": "open"},
        "generator": {"source_inventory_binary_sha256": tool_sha,
            "inputs": [reference(F / "inputs/coverage-inputs.json"), reference(Path(__file__)),
                reference(F / "inputs/source-inventory/Cargo.toml"), reference(F / "inputs/source-inventory/Cargo.lock"),
                reference(F / "inputs/source-inventory/src/main.rs")]},
        "planned_roots": config["planned_roots"], "contract_precedence": config["contract_precedence"],
        "status": "source_schema_inventory_complete_proofs_and_test_coverage_open",
        "scope_note": "Explicit source syntax inventory with cfg attributes, field types/locations and schema pointers. It is not a compiled call-closure inventory or a theorem. Uppercase literals include diagnostics/tags/result labels and are not asserted to be emitted errors. Test links are candidate evidence, not executed per-construct coverage. Primitive/library/metadata and all P1-P8 refinements remain open."}


def compare(expected, actual):
    if expected != actual:
        raise ValueError("InventoryMismatch: source, fields, schemas, configuration or generator changed")


def self_check(actual):
    # Discriminating artifact controls: omissions cannot be masked by unchanged source hashes.
    changed = json.loads(json.dumps(actual))
    changed["enums"][0]["variants"].pop()
    try:
        compare(changed, actual)
    except ValueError:
        pass
    else:
        raise ValueError("MissingVariantEscaped")
    changed = json.loads(json.dumps(actual))
    object_site = next(s for schema in changed["schemas"] for s in schema["sites"] if s["properties"])
    object_site["properties"].pop()
    try:
        compare(changed, actual)
    except ValueError:
        pass
    else:
        raise ValueError("MissingSchemaFieldEscaped")
    packet = [{"path": "synthetic.rs", "source": "struct I { a:u8 } enum E { A }"},
        {"path": "synthetic_changed.rs", "source": "struct I { a:u8, b:u64 } enum E { A, B }"}]
    catalogs, _ = inspect_sources(packet)
    before, after = catalogs
    if before["declarations"] == after["declarations"]:
        raise ValueError("ActualRustChangeEscaped")
    assert after["declarations"][0]["fields"][1]["name"] == "b"
    assert after["declarations"][1]["variants"][1]["name"] == "B"


def read_catalog(path, max_bytes=32*1024**2):
    path=guarded(path)
    data=read(path)
    if path.suffix==".gz":
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
            data=stream.read(max_bytes+1)
    if len(data)>max_bytes:raise ValueError("CoverageCatalogDecodeBound")
    return json.loads(data)

def main():
    mode = sys.argv[1]
    actual = collect()
    if mode == "collect":
        output = guarded(Path(sys.argv[2]))
        output.write_text(json.dumps(actual, indent=2) + "\n")
    elif mode == "check":
        compare(read_catalog(F / "coverage.json.gz"), actual)
    elif mode == "controls":
        self_check(actual)
    else:
        raise ValueError("UnknownInventoryMode")
    print(json.dumps({"mode": mode, "summary": actual["summary"], "result": "pass"}, sort_keys=True))


if __name__ == "__main__":
    main()
