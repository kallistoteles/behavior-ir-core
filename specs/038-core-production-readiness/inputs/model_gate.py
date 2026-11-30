"""Owned fresh Lean model checks under the existing038 resource supervisor."""
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import guarded, read

F = R / "specs/038-core-production-readiness"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")

CONTROL_TARGETS = {
    "unchecked-entity-schema": ("Core038.ValueRepresentation", "entity_schema_declared"),
    "unchecked-field-type": ("Core038.ValueRepresentation", "field_type_matches"),
    "unbound-representation-type": ("Core038.ValueRepresentation", "representation_functional"),
    "wide-int": ("Core038.Numeric", "checkedInt_sound"),
    "wide-exact": ("Core038.Numeric", "checkedExact_511_bounds"),
    "wrong-half-up": ("Core038.Numeric", "round_half_up_negative"),
    "late-overflow": ("Core038.Numeric", "integer_sum_intermediate_overflow"),
    "eager-and": ("Core038.Sequencing", "and_false"),
    "nominal-hash-only": ("Core038.ValueDomain", "sameNominal_sound"),
    "enum-hash-only": ("Core038.ValueDomain", "sameEnum_sound"),
    "erased-present": ("Core038.ValueDomain", "erase_present"),
    "omitted-entity-field": ("Core038.ValueDomain", "entity_erasure_names"),
    "nested-option": ("Core038.ValueDomain", "wellFormed_option_iff"),
    "present-type-loss": ("Core038.ValueDomain", "present_has_option_type"),
}


def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError("ModelControlAnchor")
    return source.replace(before, after, 1)


def control_source(source, module, case):
    if module == "Core038.Numeric":
        if case == "wide-int":
            return replace_once(source, "if IntValid n then .ok n else .error .overflow", ".ok n")
        if case == "wide-exact":
            return source.replace("q.num.natAbs < 2 ^ 511 ∧ q.den < 2 ^ 511", "q.num.natAbs < 2 ^ 512 ∧ q.den < 2 ^ 512", 1)
        if case == "wrong-half-up":
            return replace_once(source, "else if mode = .halfUp then (if q.num < 0 then lower else upper)",
                "else if mode = .halfUp then (if q.num < 0 then upper else lower)")
        if case == "late-overflow":
            return replace_once(source, "def intSum (xs : List Int) : Except NumericError Int := intSumFrom 0 xs",
                "def intSum (xs : List Int) : Except NumericError Int := checkedInt (xs.foldl (· + ·) 0)")
        if case in ["weak-root", "axiom-root"]:
            start = source.index("theorem checkedInt_i64_bounds")
            end = source.index("theorem checkedInt_complete", start)
            replacement = "theorem checkedInt_i64_bounds : True := by trivial\n\n"
            if case == "axiom-root":
                replacement = """axiom injectedBound : ∀ (n value : Int), checkedInt n = Except.ok value →
  -(2 ^ 63) ≤ value ∧ value ≤ 2 ^ 63 - 1
theorem checkedInt_i64_bounds (n value : Int) (h : checkedInt n = .ok value) :
    -(2 ^ 63) ≤ value ∧ value ≤ 2 ^ 63 - 1 := injectedBound n value h

"""
            return source[:start] + replacement + source[end:]
        if case == "benign-comment":
            return source + "\n-- Deliberate benign source change; all expected roots must still recheck.\n"
    if module == "Core038.ValueRepresentation":
        if case == "benign-representation-comment":
            return source + "\n-- Benign changed representation proof source; recheck every root.\n"
        if case == "unbound-representation-type":
            changed = replace_once(source, "WellTyped context value ∧ typeOf value = ty ∧ erase value = raw",
                "WellTyped context value ∧ True ∧ erase value = raw")
            return replace_once(changed, "def Represents (context : Context) (ty : Ty)",
                "def Represents (context : Context) (_ty : Ty)")
        if case in ["weak-representation-root", "axiom-representation-root"]:
            start = source.index("theorem representation_functional")
            end = source.index("end Core038.Values", start)
            replacement = "theorem representation_functional : True := by trivial\n\n"
            if case == "axiom-representation-root":
                replacement = """axiom injectedRepresentation : ∀ (context : Context) (ty : Ty) (raw : RawValue) (a b : Value),
  Represents context ty raw a → Represents context ty raw b → a = b
theorem representation_functional (context : Context) (ty : Ty) (raw : RawValue) (a b : Value)
    (ha : Represents context ty raw a) (hb : Represents context ty raw b) : a = b :=
  injectedRepresentation context ty raw a b ha hb

"""
            return source[:start] + replacement + source[end:]
    if module == "Core038.ValueDomain":
        if case == "unchecked-entity-schema":
            return replace_once(source, "(declared : context name = some schema)", "(declared : True)")
        if case == "unchecked-field-type":
            return replace_once(source, "(typed : WellTyped context value) (kind : typeOf value = ty)",
                "(typed : WellTyped context value) (kind : True)")
        if case == "benign-value-comment":
            return source + "\n-- Benign changed typed-value source; all declared roots must still recheck.\n"
        if case in ["weak-value-root", "axiom-value-root"]:
            start = source.index("theorem enum_and_id_need_context")
            end = source.index("end Core038.Values", start)
            replacement = "theorem enum_and_id_need_context : True := by trivial\n\n"
            if case == "axiom-value-root":
                replacement = """axiom injectedTypedContext : ∀ (d : EnumDecl) (entity member : String),
  erase (.enumeration d member) = erase (.identifier entity member) ∧
  typeOf (.enumeration d member) ≠ typeOf (.identifier entity member)
theorem enum_and_id_need_context (d : EnumDecl) (entity member : String) :
    erase (.enumeration d member) = erase (.identifier entity member) ∧
    typeOf (.enumeration d member) ≠ typeOf (.identifier entity member) :=
  injectedTypedContext d entity member

"""
            return source[:start] + replacement + source[end:]

        if case == "nominal-hash-only":
            return replace_once(source, "def sameNominal (a b : NominalDecl) : Bool := decide (a = b)",
                "def sameNominal (a b : NominalDecl) : Bool := decide (a.digest = b.digest)")
        if case == "enum-hash-only":
            return replace_once(source, "def sameEnum (a b : EnumDecl) : Bool := decide (a = b)",
                "def sameEnum (a b : EnumDecl) : Bool := decide (a.digest = b.digest)")
        if case == "erased-present":
            return replace_once(source, "| .present value => erase value", "| .present _ => .absent")
        if case == "omitted-entity-field":
            return replace_once(source, "| .cons name value rest => .cons name (erase value) (eraseFields rest)",
                "| .cons _ _ rest => eraseFields rest")
        if case == "nested-option":
            return replace_once(source, "| .option inner => !isOption inner && wellFormed inner",
                "| .option inner => wellFormed inner")
        if case == "present-type-loss":
            return replace_once(source, "| .present value => .option (typeOf value)",
                "| .present value => typeOf value")
    if module == "Core038.Sequencing" and case == "eager-and":
        return replace_once(source, "bind first (fun value => if value then later () else pure false)",
            "bind first (fun value => if value then later () else bind (later ()) (fun _ => pure false))")
    return source


def theorem_range(source, declaration):
    lines = source.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("theorem " + declaration + " "))
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("theorem ")), len(lines))
    return start + 1, end


def tools():
    config = json.loads(read(guarded(F / "inputs/semantic-model-tools.json")))
    for item in config["tools"]:
        path = guarded(Path(item["path"]))
        if path.stat().st_size > 512 * 1024**2:
            raise ValueError("ToolBinaryLimit")
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for block in iter(lambda: source.read(65536), b""):
                digest.update(block)
        if digest.hexdigest() != item["sha256"]:
            raise ValueError("SemanticModelToolIdentity")
    for item in config["checker_sources"]:
        data = read(guarded(R / item["path"]))
        if len(data) != item["bytes"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
            raise ValueError("SemanticModelCheckerIdentity")
    return config


def main():
    mode, name = sys.argv[1:3]
    case = sys.argv[3] if len(sys.argv) > 3 else "baseline"
    if mode not in ["smoke", "proof"] or not name.replace("-", "").isalnum():
        raise ValueError("ModelSubject")
    if case not in ["baseline", "benign-comment", "benign-value-comment", "benign-representation-comment", "weak-root", "axiom-root", "weak-value-root", "axiom-value-root", "weak-representation-root", "axiom-representation-root", *CONTROL_TARGETS]:
        raise ValueError("ModelControl")
    config = tools()
    sdk = guarded(Path(config["sdk"]))
    work = guarded(P / "model-checks" / name)
    work.mkdir(parents=True, exist_ok=False)
    project = guarded(work / "project")
    compiled = guarded(work / "compiled")
    project.mkdir(); compiled.mkdir()
    modules = ["Core038.Numeric", "Core038.Sequencing", "Core038.ValueDomain", "Core038.ValueRepresentation", "Core038.ProofRoot"]
    bindings = {}
    for module in modules:
        relative = module.replace(".", "/") + ".lean"
        data = read(guarded(F / "model" / relative))
        if len(data) > 4 * 1024**2:
            raise ValueError("ModelSourceLimit")
        target = guarded(project / relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        selected = control_source(data.decode(), module, case).encode()
        target.write_bytes(selected)
        bindings[module] = hashlib.sha256(selected).hexdigest()
    env = dict(os.environ)
    env.update(config["environment"])
    env.update(LEAN_PATH=str(compiled), LEAN_NUM_THREADS="1", MALLOC_ARENA_MAX="2")
    env.pop("LD_PRELOAD", None)
    subject = {"format": "core038.semantic-model-subject.v1", "mode": mode, "case": case,
        "source_sha256": bindings, "sdk_archive_sha256": config["archive_sha256"],
        "native_correspondence": "unestablished", "whole_model_complete": False}
    guarded(work / "subject.json").write_text(json.dumps(subject, sort_keys=True) + "\n")
    if mode == "smoke":
        for module in modules:
            output = guarded(compiled / (module.replace(".", "/") + ".olean"))
            output.parent.mkdir(parents=True, exist_ok=True)
            child = subprocess.run([str(sdk / "bin/lean"), "-j1", "-s131072", "-M4096",
                "-R", str(project), "-o", str(output),
                str(project / (module.replace(".", "/") + ".lean"))], env=env, capture_output=True, check=False)
            guarded(work / (module + ".stdout.txt")).write_bytes(child.stdout)
            guarded(work / (module + ".stderr.txt")).write_bytes(child.stderr)
            if child.returncode:
                print(child.stdout.decode(errors="replace")); print(child.stderr.decode(errors="replace"))
                if case in CONTROL_TARGETS and CONTROL_TARGETS[case][0] == module:
                    start, end = theorem_range(read(guarded(project / (module.replace(".", "/") + ".lean"))).decode(), CONTROL_TARGETS[case][1])
                    failed_lines = [int(v) for v in re.findall(r"\.lean:(\d+):\d+: error(?:\([^)]+\))?:", child.stdout.decode())]
                    if any(start <= line <= end for line in failed_lines):
                        result = {"status": "rejected_by_model_theorem", "case": case, "subject": subject,
                            "failed_module": module, "expected_failed_theorem": CONTROL_TARGETS[case][1]}
                        guarded(work / "control-result.json").write_text(json.dumps(result, sort_keys=True) + "\n")
                        print(json.dumps(result, sort_keys=True)); return
                raise ValueError("UnexpectedModelElaborationFailure:" + module)
        if case in CONTROL_TARGETS:
            raise ValueError("ModelMutationEscaped")
        print(json.dumps({"status": "model_elaborated_only", "subject": subject}, sort_keys=True))
    else:
        from check_proofs import check_declared_proof_v2
        roots = json.loads(read(guarded(F / "inputs/semantic-model-roots.json")))
        # A dependency-free owned Lake context avoids writes in old tool roots.
        guarded(project / "lakefile.toml").write_text('name = "core038_model"\nversion = "0.0.0"\n')
        try:
            result = check_declared_proof_v2(project=project, compiled=compiled, sdk=sdk,
                backend=project, env=env, modules=modules,
                roots=roots, expected_files=bindings, out=guarded(work / "check"),
                kernel_mode="selected-root-literal-replay-v2")
        except ValueError as error:
            if case not in ["weak-root", "axiom-root", "weak-value-root", "axiom-value-root", "weak-representation-root", "axiom-representation-root"]:
                raise
            audit = read(guarded(work / "check/lean-Audit/stdout.txt")).decode()
            expected = "Wrong expected theorem type" if case in ["weak-root", "weak-value-root", "weak-representation-root"] else "Unexpected transitive axiom"
            if str(error) != "DeclaredProofCommand:lean-Audit" or expected not in audit:
                raise
            result = {"status": "rejected_by_expected_type_or_axiom_audit", "case": case,
                "reason": expected, "subject": subject}
            guarded(work / "control-result.json").write_text(json.dumps(result, sort_keys=True) + "\n")
            print(json.dumps(result, sort_keys=True)); return
        if case in ["weak-root", "axiom-root", "weak-value-root", "axiom-value-root", "weak-representation-root", "axiom-representation-root"]:
            raise ValueError("ModelPolicyMutationEscaped")
        print(json.dumps({"status": result["status"], "subject": subject,
            "result_path": str(work / "check/result.json")}, sort_keys=True))


if __name__ == "__main__":
    main()
