"""Elaborate unchanged generated typing bodies with explicit model templates.

Elaboration is deliberately not a fresh-kernel/native correspondence claim.
"""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys

sys.dont_write_bytecode = True
R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import guarded, read
F = R / "specs/038-core-production-readiness"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")

def main():
    name = sys.argv[1]
    if not name.isalnum(): raise ValueError("TypingModelName")
    plan_path = guarded(Path(sys.argv[2])) if len(sys.argv)>2 else F / "inputs/typing-generated008.json"
    plan_path.resolve().relative_to(F / "inputs")
    plan = json.loads(read(plan_path))
    producer = plan.get("producer", "typing-candidate-translate008")
    input_kind = plan.get("input_kind", "translation")
    input_work = plan.get("input_work", "split008")
    if not producer.replace("-","").isalnum() or not input_work.isalnum(): raise ValueError("TypingModelProducer")
    if input_kind not in ["translation", "extraction"]: raise ValueError("TypingModelProducerKind")
    receipt = json.loads(read(guarded(F / "evidence" / producer / "receipt.json")))
    after = json.loads(read(guarded(F / "evidence" / (producer+"-source-after.json"))))
    if receipt["exit_code"] != 0 or not receipt["tree_empty"] or not receipt["group_empty"] or not after["source_unchanged"]:
        raise ValueError("TypingTranslationNotClosed")
    extraction = guarded(P / ("typing-translations" if input_kind=="translation" else "typing-extractions") / input_work)
    translated = json.loads(read(guarded(extraction / "result.json")))
    successful_input = (translated["exit_code"] == 0 and not translated["timeout"]) if input_kind=="translation" else (translated["charon_succeeded"] and translated["aeneas_succeeded"])
    if not successful_input: raise ValueError("TypingTranslationNotSuccessful")
    tools = json.loads(read(guarded(F / "inputs/tools.json")))
    recovered = json.loads(read(guarded(F / "inputs/semantic-model-tools.json")))
    lean_item = next(item for item in recovered["tools"] if Path(item["path"]).name == "lean")
    lean = guarded(Path(lean_item["path"]))
    if lean.stat().st_size > 512 * 1024**2: raise ValueError("ToolBinaryLimit")
    digest = hashlib.sha256()
    with lean.open("rb") as handle:
        for block in iter(lambda:handle.read(65536), b""): digest.update(block)
    if digest.hexdigest() != lean_item["sha256"]: raise ValueError("TypingLeanIdentity")
    work = guarded(P / "typing-models" / name); work.mkdir(parents=True, exist_ok=False)
    guarded(work / "controller.py").write_bytes(read(Path(__file__)))
    project = guarded(work / "project"); project.mkdir()
    compiled = guarded(work / "compiled"); compiled.mkdir()
    bindings = []
    for item in plan["files"]:
        source = guarded(extraction / "generated" / item["path"]); data = read(source)
        if len(data) != item["bytes"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
            raise ValueError("TypingGeneratedIdentity")
        if item["path"] not in ["Types.lean", "Funs.lean", "BehaviorCore.lean"]: continue
        relative = item["path"] if item["path"] == "BehaviorCore.lean" else "BehaviorCore/"+item["path"]
        target = guarded(project / relative); target.parent.mkdir(exist_ok=True, parents=True); target.write_bytes(data)
        bindings.append({"path":relative,"sha256":item["sha256"],"source":"unchanged_generated_body"})
    for name_key in ["TypesExternal", "FunsExternal"]:
        data = read(guarded(F / "model/TypingPrimitives" / (name_key+".lean")))
        relative = "BehaviorCore/"+name_key+".lean"; target = guarded(project / relative)
        target.write_bytes(data)
        bindings.append({"path":relative,"sha256":hashlib.sha256(data).hexdigest(),"source":"defined_generic_model_not_native_admission"})
    backend = guarded(Path(tools["backend"]))
    backend_manifest = read(guarded(backend / "lake-manifest.json"))
    packages = json.loads(backend_manifest)["packages"]
    imports = [guarded(backend / ".lake/build/lib/lean")]
    for package in packages:
        package_name = package["name"]
        if not package_name.isalnum(): raise ValueError("TypingBackendPackageName")
        path = guarded(backend / ".lake/packages" / package_name / ".lake/build/lib/lean")
        if path.is_dir(): imports.append(path)
    env = {**os.environ, **recovered["environment"], "LEAN_NUM_THREADS":"1", "MALLOC_ARENA_MAX":"2", "TMPDIR":str(P / "tmp"),
        "LEAN_PATH":os.pathsep.join([str(compiled),*[str(p) for p in imports]])}
    subject = {"format":"core038.typing-model-subject.v1", "translation":plan,
        "files":bindings,"lean_tool":lean_item,"environment":recovered["environment"],
        "sdk_archive_sha256":recovered["archive_sha256"],
        "selected_lean_path":env["LEAN_PATH"],
        "backend_manifest_sha256":hashlib.sha256(backend_manifest).hexdigest(),
        "import_validation":"Warm backend dependencies reused for elaboration; no fresh transitive native proof acceptance.",
        "address_space_bytes":8*1024**3,"lean_heap_limit_megabytes":3072,
        "resource_followup":"The4GiB local ceiling produced a failed-read diagnostic although BitVec.ir is readable; samples reached exactly4GiB virtual with~270MiB RSS. Reuse the unchanged outer8GiB ceiling, with a3GiB Lean heap limit.",
        "backend":tools["backend"],"purpose":"Elaboration only; all native/model/proof roots remain open."}
    guarded(work / "subject.json").write_text(json.dumps(subject, sort_keys=True)+"\n")
    commands = []
    def restrict(): resource.setrlimit(resource.RLIMIT_AS, (8*1024**3,8*1024**3))
    for module in ["BehaviorCore.TypesExternal", "BehaviorCore.Types", "BehaviorCore.FunsExternal", "BehaviorCore.Funs", "BehaviorCore"]:
        relative = module.replace(".","/")
        target = guarded(compiled / (relative+".olean")); target.parent.mkdir(parents=True, exist_ok=True)
        command = [str(lean), "-j1", "-s131072", "-M3072", "-R", str(project), "-o", str(target), str(project / (relative+".lean"))]
        with guarded(work / (module+".stdout.txt")).open("wb") as out, guarded(work / (module+".stderr.txt")).open("wb") as err:
            child = subprocess.run(command, env=env, stdout=out, stderr=err, timeout=300, preexec_fn=restrict, check=False)
        commands.append({"module":module,"argv":command,"exit_code":child.returncode})
        print(json.dumps(commands[-1], sort_keys=True), flush=True)
        if child.returncode: break
    for item in bindings:
        if hashlib.sha256(read(guarded(project / item["path"]))).hexdigest() != item["sha256"]:
            raise ValueError("TypingModelSourceAfter")
    successful = len(commands) == 5 and all(x["exit_code"] == 0 for x in commands)
    result = {"format":"core038.typing-model-result.v1", "commands":commands,
        "all_generated_bodies_elaborated":successful,"native_correspondence":"unestablished",
        "generic_primitive_admission":"unestablished","fresh_kernel_proof":"not_checked",
        "whole_product_complete":False}
    guarded(work / "result.json").write_text(json.dumps(result, sort_keys=True)+"\n")
    print(json.dumps(result, sort_keys=True))
    if not successful: raise SystemExit(1)

if __name__ == "__main__": main()
