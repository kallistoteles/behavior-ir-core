"""Fresh kernel check of exact declared source-bound typing laws."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import guarded, read
F = R / "specs/038-core-production-readiness"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path.insert(0, str(F / "inputs"))
from model_gate import tools

def sha(data): return hashlib.sha256(data).hexdigest()

def validate_source_inventory(refs, expected):
    if (not isinstance(refs, list)
            or any(not isinstance(item, dict) or set(item) != {"path","sha256"}
                or not isinstance(item["path"], str)
                or not isinstance(item["sha256"], str)
                or not re.fullmatch("[0-9a-f]{64}", item["sha256"]) for item in refs)
            or len(expected) != len(set(expected))
            or sorted(item["path"] for item in refs) != sorted(expected)):
        raise ValueError("TypingChainSourceInventory")

def validate_translation_chain(plan, previous):
    """Bind the closed model's unchanged bodies to this exact Rust candidate."""
    translation = previous["translation"]
    candidate_name = plan["candidate_work"]
    run = translation["producer"]
    if (translation.get("input_kind") != "extraction"
            or translation.get("input_work") != candidate_name
            or not candidate_name.isalnum()
            or not run.replace("-", "").isalnum()):
        raise ValueError("TypingChainProducerIdentity")
    candidate = guarded(P / candidate_name)
    extraction = guarded(P / "typing-extractions" / candidate_name)
    receipt = json.loads(read(guarded(F / "evidence" / run / "receipt.json")))
    after = json.loads(read(guarded(F / "evidence" / (run+"-source-after.json"))))
    if (receipt["exit_code"] != 0 or not receipt["tree_empty"]
            or not receipt["group_empty"] or not after["source_unchanged"]):
        raise ValueError("TypingChainUnclosedProducer")
    if str(extraction) not in receipt["argv"] and str(candidate) not in receipt["argv"]:
        raise ValueError("TypingChainProducerArguments")
    subject = json.loads(read(guarded(extraction / "subject.json")))
    source_case = subject["projection"].get("case")
    # The fixed pre-control baseline snapshot predates the case field.
    if source_case is None and candidate_name == "typingcandidate008": source_case = "baseline"
    if (subject["source_root"] != str(candidate)
            or source_case != plan["source_case"]):
        raise ValueError("TypingChainSourceIdentity")
    config_path = guarded(Path(subject["config_path"]))
    config_path.resolve().relative_to(F / "inputs")
    config = read(config_path)
    if sha(config) != subject["config_sha256"] or json.loads(config) != subject["config"]:
        raise ValueError("TypingChainConfiguration")
    expected_sources = subprocess.check_output([
        "/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git",
        "ls-files", "-z", "--", "crates/behavior-core/src",
        "crates/behavior-core/Cargo.toml", "Cargo.toml", "Cargo.lock"], cwd=R).decode().split("\0")
    validate_source_inventory(subject["source_bindings"], [path for path in expected_sources if path])
    for item in subject["source_bindings"]:
        relative = Path(item["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("TypingChainSourcePath")
        if sha(read(guarded(candidate / relative))) != item["sha256"]:
            raise ValueError("TypingChainChangedCandidate")
    generated = guarded(extraction / "generated")
    inventory = sorted(path.name for path in generated.iterdir() if guarded(path).is_file())
    if sorted(item["path"] for item in translation["files"]) != inventory:
        raise ValueError("TypingChainGeneratedInventory")
    project = guarded(P / "typing-models" / plan["producer_work"] / "project/BehaviorCore")
    for item in translation["files"]:
        relative = Path(item["path"])
        if len(relative.parts) != 1:
            raise ValueError("TypingChainGeneratedPath")
        data = read(guarded(generated / relative))
        if len(data) != item["bytes"] or sha(data) != item["sha256"]:
            raise ValueError("TypingChainGeneratedBytes")
        if item["path"] in ("Types.lean", "Funs.lean") and read(guarded(project / relative)) != data:
            raise ValueError("TypingChainChangedGeneratedBody")
    result = json.loads(read(guarded(extraction / "result.json")))
    if not result["charon_succeeded"] or not result["aeneas_succeeded"]:
        raise ValueError("TypingChainTranslationFailed")

def main():
    name = sys.argv[1]
    if not name.isalnum(): raise ValueError("TypingProofName")
    case = sys.argv[2] if len(sys.argv)>2 else "baseline"
    if case not in ["baseline","benign-comment","weak-root","axiom-root","wrong-shape","wrong-native","identity","identity-wrong-native","identity-weak","identity-axiom","identity-wrong-metadata","representation","representation-wrong-native","representation-weak","representation-axiom","representation-benign","support","support-wrong-native","support-weak","support-axiom","support-benign","operands","operands-weak","operands-axiom","operands-benign","operands-wrong-native","dispatch","dispatch-benign","dispatch-weak","dispatch-axiom","dispatch-wrong-native","comparisons","comparisons-benign","comparisons-weak","comparisons-axiom","comparisons-wrong-model","comparisons-wrong-metadata","heap-eq","heap-eq-benign","heap-eq-weak","heap-eq-axiom","heap-eq-wrong-model","byte-eq","byte-eq-benign","byte-eq-weak","byte-eq-axiom","byte-eq-wrong-model","byte-eq-wrong-byte","intrinsic","intrinsic-benign","intrinsic-weak","intrinsic-axiom","intrinsic-wrong-scale"]:
        raise ValueError("TypingProofControl")
    config = tools()
    intrinsic = case.startswith("intrinsic")
    byte_eq = case.startswith("byte-eq") or intrinsic
    heap_eq = case.startswith("heap-eq") or byte_eq
    comparisons = case.startswith("comparisons")
    dispatch = case.startswith("dispatch") or comparisons
    operands = case.startswith("operands") or dispatch
    identity = case.startswith("identity") or heap_eq
    representation = case.startswith("representation") or case.startswith("support") or operands
    support = case.startswith("support") or operands
    roots_file = "inputs/typing-dispatch-roots.json" if dispatch else ("inputs/typing-operands-roots.json" if operands else ("inputs/typing-support-roots.json" if support else ("inputs/typing-representation-roots.json" if representation else ("inputs/typing-identity-roots.json" if identity else "inputs/typing-proof-roots.json"))))
    if comparisons: roots_file = "inputs/typing-comparison-roots.json"
    if heap_eq: roots_file = "inputs/heap-equality-roots.json"
    if byte_eq: roots_file = "inputs/byte-equality-roots.json"
    if intrinsic: roots_file = "inputs/native-intrinsic-roots.json"
    roots = json.loads(read(guarded(F / roots_file)))
    plan = {"producer_work":"model005","producer_run":"typing-model-elaborate005","candidate_work":"typingcandidate008","source_case":"baseline"}
    if len(sys.argv)>3:
        path = guarded(Path(sys.argv[3])); path.resolve().relative_to(F/"inputs")
        plan = json.loads(read(path))
    if set(plan)!={"producer_work","producer_run","candidate_work","source_case"}: raise ValueError("TypingProofSourcePlan")
    for key in ["producer_work","producer_run","candidate_work"]:
        if not plan[key].replace("-","").isalnum(): raise ValueError("TypingProofProducerName")
    if plan["source_case"] not in ["baseline","allow-nested-option","benign-comment","wrong-conversion","ignore-nominal-scale","wrong-order-mask","wrong-integer-classifier","wrong-unary-arity","wrong-some-dispatch"]: raise ValueError("TypingProofSourceCase")
    producer = guarded(P / "typing-models" / plan["producer_work"])
    producer_receipt = guarded(F / "evidence" / plan["producer_run"] / "receipt.json")
    receipt = json.loads(read(producer_receipt))
    after = json.loads(read(guarded(F / "evidence" / (plan["producer_run"]+"-source-after.json"))))
    if receipt["exit_code"] != 0 or not receipt["tree_empty"] or not receipt["group_empty"] or not after["source_unchanged"]:
        raise ValueError("TypingProofProducerNotClosed")
    result = json.loads(read(guarded(producer / "result.json")))
    if not result["all_generated_bodies_elaborated"]: raise ValueError("TypingProofProducerFailed")
    previous = json.loads(read(guarded(producer / "subject.json")))
    validate_translation_chain(plan, previous)
    for item in previous["files"]:
        if sha(read(guarded(producer / "project" / item["path"]))) != item["sha256"]:
            raise ValueError("TypingProofProducerSource")
    heap_sources = None
    if heap_eq:
        from native_equality_sources import validate, validate_binding, PLAN
        frozen_binding=validate_binding()
        native_plan=read(guarded(F/"inputs/native-equality-source-plan001.json"))
        if sha(native_plan)!=PLAN:raise ValueError("HeapEqualitySourcePlan")
        native_root=guarded(P/"native-equality-sources001")
        native_manifest=read(guarded(native_root/"manifest.json"))
        validate(native_root,json.loads(native_manifest),json.loads(native_plan))
        status=json.loads(read(guarded(F/"evidence/native-equality-source-controls001/receipt.json")))
        after_status=json.loads(read(guarded(F/"evidence/native-equality-source-controls001-source-after.json")))
        if status["exit_code"]!=0 or not status["tree_empty"] or not status["group_empty"] or not after_status["source_unchanged"]:raise ValueError("HeapEqualitySourcesUnclosed")
        heap_sources={**frozen_binding,"plan_sha256":sha(native_plan),"manifest_sha256":sha(native_manifest),"scope":"Typed immutable heap/source-algorithm abstraction only; concrete native pointer, string/byte/scalar/intrinsic/heap adequacy remains open."}
    original = read(guarded(R / "crates/behavior-core/src/semantic/types.rs"))
    candidate = read(guarded(P / plan["candidate_work"] / "crates/behavior-core/src/semantic/types.rs"))
    baseline = read(guarded(P / "typingcandidate008/crates/behavior-core/src/semantic/types.rs"))
    def function(data):
        start = data.index(b"pub fn check_type(")
        return data[start:data.index(b"\n/// How a value",start)]
    expected = baseline
    if plan["source_case"] == "allow-nested-option":
        before = b"Type::Option(inner) if matches!(**inner, Type::Option(_)) => Err(TypeCode::NestedOption),"
        if expected.count(before)!=1 or case!="wrong-native": raise ValueError("TypingWrongNativeControlPlan")
        expected = expected.replace(before,b"Type::Option(inner) if matches!(**inner, Type::Option(_)) => Ok(()),",1)
    elif plan["source_case"] == "wrong-some-dispatch":
        before = b"fn exact_op(sig: &OpSig, operands: &[Type]) -> Option<Typed> {\n"
        if expected.count(before)!=1 or case!="dispatch-wrong-native": raise ValueError("TypingWrongDispatchPlan")
        expected = expected.replace(before,before+b"    if matches!(sig, OpSig::Some) { return None; }\n",1)
    elif plan["source_case"] == "wrong-unary-arity":
        before = b"if operands.len() != 1 { return Err(TypeCode::TypeMismatch); }"
        if expected.count(before)!=1 or case!="operands-wrong-native": raise ValueError("TypingWrongArityPlan")
        expected = expected.replace(before,b"if operands.len() > 2 { return Err(TypeCode::TypeMismatch); }",1)
    elif plan["source_case"] == "wrong-integer-classifier":
        before = b"matches!(self, Type::Int | Type::Decimal)"
        if expected.count(before)!=1 or case!="support-wrong-native": raise ValueError("TypingWrongNumericPlan")
        expected = expected.replace(before,b"matches!(self, Type::Decimal)",1)
    elif plan["source_case"] == "wrong-order-mask":
        before = b"pub const ORDER: u8 = 1;"
        if expected.count(before)!=1 or case!="representation-wrong-native": raise ValueError("TypingWrongPermissionPlan")
        expected = expected.replace(before,b"pub const ORDER: u8 = 2;",1)
    elif plan["source_case"] == "ignore-nominal-scale":
        from typing_candidate import ignore_nominal_scale
        if case not in ["identity-wrong-metadata","comparisons-wrong-metadata"]: raise ValueError("TypingWrongMetadataPlan")
        expected = ignore_nominal_scale(expected.decode()).encode()
    elif plan["source_case"] == "wrong-conversion":
        before = b"(Type::Decimal, Type::Int) => Some(Conv::ToDecimal),"
        if expected.count(before)!=1 or case!="identity-wrong-native": raise ValueError("TypingWrongConversionPlan")
        expected = expected.replace(before,b"(Type::Decimal, Type::Int) => Some(Conv::Keep),",1)
    elif plan["source_case"] == "benign-comment":
        expected += b"\n// Benign source-control comment; no Rust code or metadata changed.\n"
    if case=="identity-wrong-native" and plan["source_case"]!="wrong-conversion": raise ValueError("TypingWrongConversionRequired")
    if case=="identity-wrong-metadata" and plan["source_case"]!="ignore-nominal-scale": raise ValueError("TypingWrongMetadataRequired")
    if case=="representation-wrong-native" and plan["source_case"]!="wrong-order-mask": raise ValueError("TypingWrongPermissionRequired")
    if case=="dispatch-wrong-native" and plan["source_case"]!="wrong-some-dispatch": raise ValueError("TypingWrongDispatchRequired")
    if case=="operands-wrong-native" and plan["source_case"]!="wrong-unary-arity": raise ValueError("TypingWrongArityRequired")
    if case=="support-wrong-native" and plan["source_case"]!="wrong-integer-classifier": raise ValueError("TypingWrongNumericRequired")
    if case=="comparisons-wrong-metadata" and plan["source_case"]!="ignore-nominal-scale": raise ValueError("TypingWrongMetadataRequired")
    if candidate != expected: raise ValueError("TypingProofCandidateSourceCase")
    if case=="wrong-native" and plan["source_case"]!="allow-nested-option": raise ValueError("TypingWrongNativeControlRequired")
    if sha(original) != "70158ea665cddff0775201f9a0bebef647f757e83d8cda6ca2080603e3edb0bd" or (case!="wrong-native" and function(original) != function(candidate)):
        raise ValueError("TypingProofOriginalFunctionChanged")
    def pair_source(data):
        start = data.index(b"fn nominal_pair")
        return data[start:data.index(b"\n}\n",start)+3]
    if comparisons and pair_source(original) != pair_source(candidate): raise ValueError("TypingOriginalNominalPairSourceChanged")
    work = guarded(P / "typing-proofs" / name); work.mkdir(parents=True, exist_ok=False)
    guarded(work / "controller.py").write_bytes(read(Path(__file__)))
    project = guarded(work / "project"); project.mkdir()
    compiled = guarded(work / "compiled"); compiled.mkdir()
    imports = guarded(work / "imports"); imports.mkdir()
    native_tools = json.loads(read(guarded(F / "inputs/tools.json")))
    backend = guarded(Path(native_tools["backend"]))
    entries = []
    canonical = guarded(P / "typing-proofs/shape002/imports")
    canonical_receipt = read(guarded(F / "evidence/typing-shape-proof002/receipt.json"))
    canonical_status = json.loads(canonical_receipt)
    canonical_after = json.loads(read(guarded(F / "evidence/typing-shape-proof002-source-after.json")))
    if not canonical_status["tree_empty"] or not canonical_status["group_empty"] or not canonical_after["source_unchanged"]:
        raise ValueError("UnclosedTypingImportReuse")
    # The proof engine's dependency paths cover external Lake packages, not
    # Aeneas's own output directory. Freeze that complete read-only directory
    # in the declared import context instead of using an undeclared search path.
    library = guarded(backend / ".lake/build/lib/lean")
    def copy_library(directory):
        for source in sorted(guarded(directory).iterdir()):
            source = guarded(source)
            if source.is_dir(): copy_library(source); continue
            if not source.is_file(): raise ValueError("TypingLibraryImportKind")
            relative = str(source.relative_to(library)); data = read(source)
            target = guarded(imports / relative)
            if target.exists(): raise ValueError("TypingImportCollision")
            retained = guarded(canonical / relative)
            if read(retained) != data or retained.stat().st_mode & 0o777 not in (0o600,0o644):
                raise ValueError("TypingImportReuseIdentity")
            target.parent.mkdir(parents=True, exist_ok=True); os.link(retained,target)
            entries.append({"path":relative,"bytes":len(data),"sha256":sha(data)})
            if len(entries)>4096 or sum(item["bytes"] for item in entries)>256*1024**2:
                raise ValueError("TypingLibraryImportBudget")
    copy_library(library)
    # All application imports are source-bound outputs of the closed producer.
    # They supply declarations, never acceptance: selected transitive terms will
    # be exported and checked again by the fresh kernel below.
    for source in sorted(guarded(producer / "compiled").rglob("*")):
        source = guarded(source)
        if not source.is_file(): continue
        relative = str(source.relative_to(producer / "compiled"))
        if not relative.startswith("BehaviorCore"): raise ValueError("UnexpectedTypingProducerOutput")
        data = read(source); target = guarded(imports / relative)
        target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        entries.append({"path":relative,"bytes":len(data),"sha256":sha(data)})
    modules = ["Core038.TypingIdentity"] if identity else (["Core038.Numeric", "Core038.ValueDomain", "Core038.TypingRules", "Core038.TypingIdentity", "Core038.TypingCheck", "Core038.TypingRepresentation"] if representation else ["Core038.Numeric", "Core038.ValueDomain", "Core038.TypingCheck"])
    if support: modules += ["Core038.TypingOperators", "Core038.TypingSupport"]
    if operands: modules += ["Core038.UnaryTyping", "Core038.TypingOperands"]
    if dispatch: modules += ["Core038.UnaryDispatch", "Core038.TypingDispatch"]
    if comparisons: modules += ["Core038.ComparisonTyping", "Core038.TypingComparisons"]
    if heap_eq: modules += ["Core038.HeapEquality"]
    if byte_eq: modules += ["Core038.ByteEquality"]
    if intrinsic: modules += ["Core038.NativeEqualityOrder", "Core038.NativeIntrinsics"]
    bindings = {}
    for module in modules:
        relative = module.replace(".","/")+".lean"
        typing_sources = {"Core038.TypingIdentity":"Identity.lean","Core038.TypingCheck":"CheckType.lean","Core038.TypingRepresentation":"Representation.lean","Core038.TypingSupport":"Support.lean","Core038.TypingOperands":"Operands.lean","Core038.TypingDispatch":"Dispatch.lean","Core038.TypingComparisons":"Comparisons.lean","Core038.HeapEquality":"HeapEquality.lean","Core038.ByteEquality":"ByteEquality.lean","Core038.NativeEqualityOrder":"NativeEqualityOrder.lean","Core038.NativeIntrinsics":"NativeIntrinsics.lean"}
        source = F / "model/TypingPrimitives" / typing_sources[module] if module in typing_sources else F / "model" / relative
        data = read(guarded(source))
        if identity and case in ["identity-weak","identity-axiom"]:
            text = data.decode(); start = text.index("theorem coerce_exact"); end = text.index("end Core038.TypingIdentity",start)
            replacement = "theorem coerce_exact : True := by trivial\n\n"
            if case == "identity-axiom":
                ty = roots[1]["expected_type"]
                replacement = "axiom injectedIdentityLaw : "+ty+"\ntheorem coerce_exact : "+ty+" := injectedIdentityLaw\n\n"
            data = (text[:start]+replacement+text[end:]).encode()
        if module == "Core038.TypingRepresentation":
            text = data.decode()
            if case == "representation-benign": text += "\n-- Benign changed representation source; all complete fields and expected laws remain.\n"
            if case in ["representation-weak","representation-axiom"]:
                start = text.index("theorem extracted_permission_flags"); end = text.index("end Core038.TypingRepresentation",start)
                replacement = "theorem extracted_permission_flags : True := by trivial\n\n"
                if case == "representation-axiom":
                    ty = next(root["expected_type"] for root in roots if root["declaration"]=="Core038.TypingRepresentation.extracted_permission_flags")
                    replacement = "axiom injectedRepresentationLaw : "+ty+"\ntheorem extracted_permission_flags : "+ty+" := injectedRepresentationLaw\n\n"
                text = text[:start]+replacement+text[end:]
            data = text.encode()
        if module == "Core038.HeapEquality":
            text=data.decode()
            if case=="heap-eq-benign":text += "\n-- Benign changed heap-view proof source; all expected types remain.\n"
            if case=="heap-eq-wrong-model":
                before="some (decide (a = b))"
                # Mutate only the source algorithm, leaving every theorem type unchanged.
                limit=text.index("def payloadCalls")
                if text[:limit].count(before)!=1:raise ValueError("HeapEqualityMutationAnchor")
                text=text[:limit].replace(before,"some (decide (a = a ∨ b = b))",1)+text[limit:]
            if case in ["heap-eq-weak","heap-eq-axiom"]:
                start=text.index("theorem alias_call_count_differs");end=text.index("end Core038.HeapEquality",start)
                replacement="theorem alias_call_count_differs : True := by trivial\n\n"
                if case=="heap-eq-axiom":
                    ty=next(root["expected_type"] for root in roots if root["declaration"]=="Core038.HeapEquality.alias_call_count_differs")
                    replacement="axiom injectedHeapLaw : "+ty+"\ntheorem alias_call_count_differs : "+ty+" := injectedHeapLaw\n\n"
                text=text[:start]+replacement+text[end:]
            data=text.encode()
        if module == "Core038.ByteEquality":
            text=data.decode()
            if case=="byte-eq-benign":text += "\n-- Benign changed byte-view proof source; all expected contracts remain.\n"
            if case=="byte-eq-wrong-model":
                before="if a.length = b.length then byteEq a b else false"
                if text.count(before)!=1:raise ValueError("ByteSliceMutationAnchor")
                text=text.replace(before,"if a.length = b.length then true else false",1)
            if case=="byte-eq-wrong-byte":
                before="UInt8.ofNat value.val"
                if text.count(before)!=1:raise ValueError("ByteScalarMutationAnchor")
                text=text.replace(before,"UInt8.ofNat (value.val % 16)",1)
            if case in ["byte-eq-weak","byte-eq-axiom"]:
                start=text.index("theorem enum_arc_bridge");end=text.index("end Core038.ByteEquality",start)
                replacement="theorem enum_arc_bridge : True := by trivial\n\n"
                if case=="byte-eq-axiom":
                    ty=next(root["expected_type"] for root in roots if root["declaration"]=="Core038.ByteEquality.enum_arc_bridge")
                    replacement="axiom injectedByteLaw : "+ty+"\ntheorem enum_arc_bridge : "+ty+" := injectedByteLaw\n\n"
                text=text[:start]+replacement+text[end:]
            data=text.encode()
        if module == "Core038.NativeIntrinsics":
            text=data.decode()
            if case=="intrinsic-benign":text += "\n-- Benign changed intrinsic composition proof source.\n"
            if case=="intrinsic-wrong-scale":
                before="decide (a.scale = b.scale)"
                if text.count(before)!=1:raise ValueError("IntrinsicScaleMutationAnchor")
                text=text.replace(before,"decide (a.scale = a.scale ∧ b.scale = b.scale)",1)
            if case in ["intrinsic-weak","intrinsic-axiom"]:
                start=text.index("theorem enum_payload");end=text.index("end Core038.NativeIntrinsics",start)
                replacement="theorem enum_payload : True := by trivial\n\n"
                if case=="intrinsic-axiom":
                    ty=roots[-1]["expected_type"]
                    replacement="axiom injectedIntrinsicLaw : "+ty+"\ntheorem enum_payload : "+ty+" := injectedIntrinsicLaw\n\n"
                text=text[:start]+replacement+text[end:]
            data=text.encode()
        if module == "Core038.TypingComparisons":
            text = data.decode()
            if case == "comparisons-benign": text += "\n-- Benign proof source comment; exact native helper bytes and expected roots remain.\n"
            if case == "comparisons-wrong-model":
                before = "if x.value = y.value then some x else none"
                if text.count(before)!=1: raise ValueError("ComparisonWrongModelAnchor")
                text = text.replace(before,"if x.value = y.value ∨ True then some x else none",1)
            if case in ["comparisons-weak","comparisons-axiom"]:
                start = text.index("theorem nominal_pair_exact"); end = text.index("end Core038.TypingComparisons",start)
                replacement = "theorem nominal_pair_exact : True := by trivial\n\n"
                if case == "comparisons-axiom":
                    ty = next(root["expected_type"] for root in roots if root["declaration"]=="Core038.TypingComparisons.nominal_pair_exact")
                    replacement = "axiom injectedComparisonLaw : "+ty+"\ntheorem nominal_pair_exact : "+ty+" := injectedComparisonLaw\n\n"
                text = text[:start]+replacement+text[end:]
            data = text.encode()
        if module == "Core038.TypingDispatch":
            text = data.decode()
            if case == "dispatch-benign": text += "\n-- Benign public dispatch proof comment.\n"
            if case in ["dispatch-weak","dispatch-axiom"]:
                start = text.index("theorem present_exact"); end = text.index("end Core038.TypingDispatch",start)
                replacement = "theorem present_exact : True := by trivial\n\n"
                if case == "dispatch-axiom":
                    ty = next(root["expected_type"] for root in roots if root["declaration"]=="Core038.TypingDispatch.present_exact")
                    replacement = "axiom injectedDispatchLaw : "+ty+"\ntheorem present_exact : "+ty+" := injectedDispatchLaw\n\n"
                text = text[:start]+replacement+text[end:]
            data = text.encode()
        if module == "Core038.TypingOperands":
            text = data.decode()
            if case == "operands-benign": text += "\n-- Benign operand proof comment.\n"
            if case in ["operands-weak","operands-axiom"]:
                start = text.index("theorem present_exact"); end = text.index("end Core038.TypingOperands",start)
                replacement = "theorem present_exact : True := by trivial\n\n"
                if case == "operands-axiom":
                    ty = next(root["expected_type"] for root in roots if root["declaration"]=="Core038.TypingOperands.present_exact")
                    replacement = "axiom injectedOperandsLaw : "+ty+"\ntheorem present_exact : "+ty+" := injectedOperandsLaw\n\n"
                text = text[:start]+replacement+text[end:]
            data = text.encode()
        if module == "Core038.TypingSupport":
            text = data.decode()
            if case == "support-benign": text += "\n-- Benign changed support proof source; all complete expected laws remain.\n"
            if case in ["support-weak","support-axiom"]:
                start = text.index("theorem promotion_exact"); end = text.index("end Core038.TypingSupport",start)
                replacement = "theorem promotion_exact : True := by trivial\n\n"
                if case == "support-axiom":
                    ty = next(root["expected_type"] for root in roots if root["declaration"]=="Core038.TypingSupport.promotion_exact")
                    replacement = "axiom injectedSupportLaw : "+ty+"\ntheorem promotion_exact : "+ty+" := injectedSupportLaw\n\n"
                text = text[:start]+replacement+text[end:]
            data = text.encode()
        if module == "Core038.TypingCheck":
            text = data.decode()
            if case == "benign-comment": text += "\n-- Benign changed proof source; exact generated source/imports and expected roots remain.\n"
            if case == "wrong-shape":
                before = "SameOptionShape (.Option a) (.option b)"
                if text.count(before)!=1: raise ValueError("TypingShapeControlAnchor")
                text = text.replace(before,"SameOptionShape (.Option (.Option a)) (.option b)",1)
            if case in ["weak-root","axiom-root"]:
                start = text.index("theorem check_type_matches_shape")
                end = text.index("theorem nested_option_exact_error",start)
                replacement = "theorem check_type_matches_shape : True := by trivial\n\n"
                if case == "axiom-root":
                    ty = roots[0]["expected_type"]
                    replacement = "axiom injectedTypingLaw : "+ty+"\ntheorem check_type_matches_shape : "+ty+" := injectedTypingLaw\n\n"
                text = text[:start]+replacement+text[end:]
            data = text.encode()
        if operands and module != ("Core038.TypingComparisons" if comparisons else ("Core038.TypingDispatch" if dispatch else "Core038.TypingOperands")) and data != read(guarded(source)):
            raise ValueError("OperandControlEscapedModule")
        target = guarded(project / relative)
        target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data); bindings[module] = sha(data)
    from nonpos_lean_probe_v2 import dependency_library_paths
    env = {**os.environ, **config["environment"], "LEAN_NUM_THREADS":"1", "MALLOC_ARENA_MAX":"2",
        "TMPDIR":str(P / "tmp"), "LEAN_PATH":os.pathsep.join(map(str,[compiled,imports,*dependency_library_paths(backend)]))}
    env.pop("LD_PRELOAD",None)
    imported = {"format":"core036.declared-import-context.v2","root":str(imports),"entries":entries}
    subject = {"format":("core038.native-intrinsic-composition.v1" if intrinsic else "core038.byte-equality-proof-subject.v1" if byte_eq else "core038.heap-equality-proof-subject.v1" if heap_eq else ("core038.typing-comparison-proof-subject.v1" if comparisons else ("core038.typing-representation-proof-subject.v1" if representation else "core038.typing-shape-proof-subject.v1"))),"heap_source_bindings":heap_sources,"case":case,
        "standard_library_import_reuse":{"canonical":str(canonical),"closed_receipt_sha256":sha(canonical_receipt),
            "method":"Only byte/mode-verified read-only owned standard-library snapshots share inodes. No old tool inode or application import is linked. Never edit imports in place; complete imported inventory rechecked by the unchanged proof engine."},
        "producer_subject_sha256":sha(read(producer / "subject.json")),
        "producer_receipt_sha256":sha(read(producer_receipt)),"source_plan":plan,
        "application_imports":imported,"expected_sources":bindings,"roots":roots,
        "original_owner_sha256":sha(original),"candidate_owner_sha256":sha(candidate),
        "original_nominal_pair_sha256":sha(pair_source(original)),"candidate_nominal_pair_sha256":sha(pair_source(candidate)),"nominal_pair_source_identical":pair_source(original)==pair_source(candidate),
        "original_check_type_source_sha256":sha(function(original)),"candidate_check_type_source_sha256":sha(function(candidate)),
        "check_type_source_identical":function(original)==function(candidate),
        "scope":("Conditional composition of explicit compare_bytes/raw32 compiler contracts with complete byte/value views and actual ops-first pure field order. Native span/provenance/caller representation and machine/compiler adequacy remain open; no application-result axiom or whole-Core acceptance." if intrinsic else "Read-only byte/text/U8 and complete NominalInfo/EnumInfo value-view/pointer model composition only. Actual native field/span/provenance/intrinsic/UTF-8/compiler adequacy remains open; no clone/allocator or whole-Core acceptance." if byte_eq else "Typed immutable heap/source pointer-shortcut view, complete extracted NominalInfo/EnumInfo payload model instantiations and explicit effect/nonreflexive counterexamples. Concrete native heap/UTF-8/scalar/intrinsic adequacy and whole Core remain open." if heap_eq else "Complete extracted common-nominal selection: all raw type constructors and complete represented metadata; the production helper source bytes are identical. Full ordering/equality public dispatch, native/library/heap/resource and whole Core remain open." if comparisons else "Complete extracted public Not/IsNone/IsSome/Some typing, exact pre-dispatch scans and Some Exact rejection. Native/library/compiler/cfg/refactor correspondence, other operators and whole Core remain open." if dispatch else "Exact arity and three unary branch helpers against independent semantics; public exact_op dispatcher, native/library/cfg correspondence and whole Core remain open." if operands else "Complete field-preserving extracted-carrier/independent-model representation laws. No native heap/library/compiler/cfg admission follows. Whole Core remains incomplete." if representation else ("Full raw type/metadata equality and exact conversion of the source-bound extracted candidate. No mask/scale truncation or hash injectivity assumption. Rust heap/library/compiler/cfg adequacy and whole-Core remain unestablished." if identity else "Candidate check_type option-shape law against the independent model, all type constructors. Ordinary/benign cases retain production function bytes; wrong-native explicitly changes one branch and must fail the semantic theorem. Complete metadata/native/library/cfg refinement is not established. Other67 bodies and whole-Core P1-P8 remain open."))}
    guarded(work / "subject.json").write_text(json.dumps(subject,sort_keys=True)+"\n")
    from check_proofs import check_declared_proof_v2
    try:
        checked = check_declared_proof_v2(project=project,compiled=compiled,sdk=Path(config["sdk"]),backend=backend,
            env=env,modules=modules,roots=roots,expected_files=bindings,out=guarded(work / "check"),
            kernel_mode="selected-root-literal-replay-v2",imported_context=imported)
    except ValueError as error:
        if case in ["weak-root","axiom-root","identity-weak","identity-axiom","representation-weak","representation-axiom","support-weak","support-axiom","operands-weak","operands-axiom","dispatch-weak","dispatch-axiom","comparisons-weak","comparisons-axiom","heap-eq-weak","heap-eq-axiom","byte-eq-weak","byte-eq-axiom","intrinsic-weak","intrinsic-axiom"]:
            audit = read(guarded(work / "check/lean-Audit/stdout.txt")).decode()
            reason = "Wrong expected theorem type" if case in ["weak-root","identity-weak","representation-weak","support-weak","operands-weak","dispatch-weak","comparisons-weak","heap-eq-weak","byte-eq-weak","intrinsic-weak"] else "Unexpected transitive axiom"
            if str(error)!="DeclaredProofCommand:lean-Audit" or reason not in audit: raise
            if case=="operands-axiom" and "Unexpected transitive axiom in Core038.TypingOperands.present_exact" not in audit: raise
            if case=="dispatch-axiom" and "Unexpected transitive axiom in Core038.TypingDispatch.present_exact" not in audit: raise
        elif case in ["wrong-shape","wrong-native","identity-wrong-native","identity-wrong-metadata","representation-wrong-native","support-wrong-native","operands-wrong-native","dispatch-wrong-native","comparisons-wrong-model","comparisons-wrong-metadata","heap-eq-wrong-model","byte-eq-wrong-model","byte-eq-wrong-byte","intrinsic-wrong-scale"]:
            from model_gate import theorem_range
            if case=="intrinsic-wrong-scale": module_name, theorem_name = "NativeIntrinsics", "nominal_model"
            elif case=="byte-eq-wrong-model": module_name, theorem_name = "ByteEquality", "slice_eq_exact"
            elif case=="byte-eq-wrong-byte": module_name, theorem_name = "ByteEquality", "toByte_nat"
            elif case=="heap-eq-wrong-model": module_name, theorem_name = "HeapEquality", "view_eq_exact"
            elif case=="comparisons-wrong-model": module_name, theorem_name = "TypingComparisons", "nominal_pair_raw"
            elif case=="comparisons-wrong-metadata": module_name, theorem_name = "TypingIdentity", "nominal_eq_exact"
            elif dispatch: module_name, theorem_name = "TypingDispatch", "op_present_pre"
            elif operands: module_name, theorem_name = "TypingOperands", "one_operand_exact"
            elif support: module_name, theorem_name = "TypingSupport", "numeric_exact"
            elif representation: module_name, theorem_name = "TypingRepresentation", "extracted_permission_flags"
            elif identity: module_name, theorem_name = "TypingIdentity", ("nominal_eq_exact" if case=="identity-wrong-metadata" else "coerce_exact")
            else: module_name, theorem_name = "TypingCheck", "check_type_matches_shape"
            source = read(project / ("Core038/"+module_name+".lean")).decode()
            start,end = theorem_range(source,theorem_name)
            label = "lean-Core038-"+module_name
            diagnostic = read(work / ("check/"+label+"/stdout.txt")).decode()
            lines = [int(v)for v in re.findall(r"\.lean:(\d+):\d+: error(?:\([^)]+\))?:",diagnostic)]
            semantic_failure = "unsolved goals" in diagnostic
            if case=="intrinsic-wrong-scale": semantic_failure = semantic_failure or "Type mismatch" in diagnostic
            if case=="comparisons-wrong-model":
                semantic_failure = semantic_failure or "Tactic `split_ifs` failed: no if-then-else conditions to split" in diagnostic
                if "Variable name `y` is not explicitly referenced" in diagnostic: raise
            if str(error)!="DeclaredProofCommand:"+label or not semantic_failure or not any(start<=line<=end for line in lines): raise
            reason = "Changed option-nesting relation rejected at the expected semantic theorem" if case=="wrong-shape" else "Actually changed, extracted Rust check_type rejected at the expected semantic theorem"
            if representation: reason = "Actually compiled/extracted wrong Rust ORDER bit rejected at the exact permission-flag theorem"
            if support: reason = "Actually compiled/extracted wrong Rust Int numeric classifier rejected at the exact numeric theorem"
            if identity: reason = "Actually compiled/extracted wrong Rust conversion rejected at the exact conversion theorem"
            if operands: reason = "Actually compiled/extracted wrong Rust unary arity rejected at one_operand_exact"
            if dispatch: reason = "Actually compiled/extracted Rust bypass of Some pre-dispatch rejected at op_present_pre"
            if case=="intrinsic-wrong-scale": reason = "Omitted native optional-scale comparison rejected at nominal_model"
            if case=="byte-eq-wrong-model": reason = "Wrong equal-length/different-content slice result rejected at slice_eq_exact"
            if case=="byte-eq-wrong-byte": reason = "Lossy four-bit byte projection rejected at toByte_nat"
            if case=="heap-eq-wrong-model": reason = "Wrong different-address payload comparison rejected at view_eq_exact"
            if case=="comparisons-wrong-model": reason = "Wrong independent common-nominal selector rejected at nominal_pair_raw"
            if case=="comparisons-wrong-metadata": reason = "Actually compiled/extracted omitted nominal scale rejected in prerequisite nominal_eq_exact; no downstream comparison acceptance"
            if case=="identity-wrong-metadata": reason = "Actually compiled/extracted Rust metadata omission rejected at complete nominal equality theorem"
        else: raise
        result = {"status":"rejected_by_expected_semantic_or_audit_control","case":case,"reason":reason,"whole_product_complete":False}
        guarded(work / "control-result.json").write_text(json.dumps(result,sort_keys=True)+"\n")
        print(json.dumps(result,sort_keys=True)); return
    if case in ["weak-root","axiom-root","wrong-shape","wrong-native","identity-weak","identity-axiom","identity-wrong-native","identity-wrong-metadata","representation-wrong-native","representation-weak","representation-axiom","support-wrong-native","support-weak","support-axiom","operands-weak","operands-axiom","operands-wrong-native","dispatch-weak","dispatch-axiom","dispatch-wrong-native","comparisons-weak","comparisons-axiom","comparisons-wrong-model","comparisons-wrong-metadata","heap-eq-weak","heap-eq-axiom","heap-eq-wrong-model","byte-eq-wrong-model","byte-eq-wrong-byte","byte-eq-weak","byte-eq-axiom","intrinsic-weak","intrinsic-axiom","intrinsic-wrong-scale"]: raise ValueError("TypingProofControlEscaped")
    result = {"status":checked["status"],"case":case,"result_path":str(work / "check/result.json"),"whole_product_complete":False}
    guarded(work / "result.json").write_text(json.dumps(result,sort_keys=True)+"\n")
    print(json.dumps(result,sort_keys=True))

if __name__ == "__main__": main()
