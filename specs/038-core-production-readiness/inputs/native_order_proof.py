"""Fresh checks of pure native-order adaptation and its explicit failure boundary."""
import hashlib,json,os,re,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path[:0]=[str(R/"experiments/kernel037"),str(F/"inputs")]
from runner import read,guarded
from model_gate import tools,theorem_range
from check_proofs import check_declared_proof_v2
sha=lambda data:hashlib.sha256(data).hexdigest()
def main():
    name=sys.argv[1];case=sys.argv[2] if len(sys.argv)>2 else "baseline"
    if not name.isalnum() or case not in ["baseline","benign","wrong-order","weak","axiom"]:raise ValueError("NativeOrderCase")
    config=tools();sdk=guarded(Path(config["sdk"]))
    work=guarded(P/"typing-proofs"/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
    project=guarded(work/"project");compiled=guarded(work/"compiled");project.mkdir();compiled.mkdir()
    guarded(work/"controller.py").write_bytes(read(Path(__file__)))
    module="Core038.NativeEqualityOrder";source=read(guarded(F/"model/TypingPrimitives/NativeEqualityOrder.lean")).decode()
    roots=json.loads(read(guarded(F/"inputs/native-equality-order-roots.json")))
    if case=="benign":source+="\n-- Benign changed source; exact expected contracts retained.\n"
    if case=="wrong-order":
        before="((((operations && name) && underlying) && scale) && digest)"
        if source.count(before)!=1:raise ValueError("NativeOrderMutationAnchor")
        source=source.replace(before,"(((((operations || !operations) && name) && underlying) && scale) && digest)",1)
    if case in ["weak","axiom"]:
        start=source.index("theorem bounded_cursor");end=source.index("end Core038.NativeEqualityOrder",start)
        replacement="theorem bounded_cursor : True := by trivial\n"
        if case=="axiom":
            ty=roots[-1]["expected_type"];replacement="axiom injectedOrderLaw : "+ty+"\ntheorem bounded_cursor : "+ty+" := injectedOrderLaw\n"
        source=source[:start]+replacement+source[end:]
    path=guarded(project/"Core038/NativeEqualityOrder.lean");path.parent.mkdir();path.write_text(source)
    guarded(project/"lakefile.toml").write_text('name = "core038_native_order"\nversion = "0.0.0"\n')
    bindings={module:sha(source.encode())};env={**os.environ,**config["environment"],"LEAN_PATH":str(compiled),"LEAN_NUM_THREADS":"1","MALLOC_ARENA_MAX":"2"};env.pop("LD_PRELOAD",None)
    guarded(work/"subject.json").write_text(json.dumps({"format":"core038.native-order-proof.v1","case":case,"source_sha256":bindings,"roots":roots,"scope":"Pure Boolean reordering and bounded source-loop arithmetic, plus explicit fallible-order counterexample. No Rust MIR decoder, native source/heap/library adequacy or whole-Core acceptance.","whole_product_complete":False},indent=2)+"\n")
    try:
        result=check_declared_proof_v2(project=project,compiled=compiled,sdk=sdk,backend=project,env=env,modules=[module],roots=roots,expected_files=bindings,out=guarded(work/"check"),kernel_mode="selected-root-literal-replay-v2")
    except ValueError as error:
        if case in ["weak","axiom"]:
            audit=read(guarded(work/"check/lean-Audit/stdout.txt")).decode();reason="Wrong expected theorem type" if case=="weak" else "Unexpected transitive axiom"
            if str(error)!="DeclaredProofCommand:lean-Audit" or reason not in audit:raise
        elif case=="wrong-order":
            diagnostic=read(guarded(work/"check/lean-Core038-NativeEqualityOrder/stdout.txt")).decode();start,end=theorem_range(source,"pure_order");lines=[int(v) for v in re.findall(r"\.lean:(\d+):\d+: error(?:\([^)]+\))?:",diagnostic)]
            if str(error)!="DeclaredProofCommand:lean-Core038-NativeEqualityOrder" or "unsolved goals" not in diagnostic or not any(start<=line<=end for line in lines):raise
            reason="Omitted operation-byte comparison rejected at pure_order"
        else:raise
        result={"status":"rejected_by_expected_semantic_or_audit_control","case":case,"reason":reason,"whole_product_complete":False}
        guarded(work/"control-result.json").write_text(json.dumps(result)+"\n");print(json.dumps(result));return
    if case in ["wrong-order","weak","axiom"]:raise ValueError("NativeOrderControlEscaped")
    guarded(work/"result.json").write_text(json.dumps({"status":result["status"],"case":case,"whole_product_complete":False})+"\n");print(json.dumps({"status":result["status"],"roots":len(roots),"whole_product_complete":False}))
if __name__=="__main__":main()
