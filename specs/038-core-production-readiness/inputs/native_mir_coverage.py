"""Frozen native MIR evidence; field/callee coverage is not semantic verification."""
import hashlib,json,re,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path.insert(0,str(R/"experiments/kernel037"))
from runner import read,guarded
CONFIG_SHA="6bcf43700295d62f573bab8b53242ab86563c5afe0f656fc4b2c6ec78f59ccd3"
sha=lambda data:hashlib.sha256(data).hexdigest()
def calls(text):
    return [line.split(" = ",1)[1].split("(",1)[0].strip() for line in text.splitlines() if " = " in line and "-> [return:" in line]
def nominal_fields(text):
    fields={side:[int(v) for v in re.findall(r"\(\(\*_"+side+r"\)\.(\d+):",text)] for side in ['1','2']}
    if any(v!=[2,0,1,3,4] for v in fields.values()):raise ValueError("NativeNominalFieldCoverage")
    return fields
def optimized_calls(text,kind):
    expected={"raw_eq::<[u8; 32]>","compare_bytes"}
    if kind=="enum":expected.add("<std::string::String as core::slice::cmp::SlicePartialEq<std::string::String>>::equal_same_length")
    observed=set(calls(text))
    if observed!=expected:raise ValueError("NativeRemainingCalleeCoverage")
    return sorted(observed)
def main():
    raw=read(guarded(F/"inputs/native-equality-mir-bindings001.json"))
    if sha(raw)!=CONFIG_SHA:raise ValueError("NativeMirBindingConfiguration")
    config=json.loads(raw)
    if sha(read(guarded(R/config["native_owner"]["path"])))!=config["native_owner"]["sha256"]:raise ValueError("NativeMirOwnerChanged")
    for row in config["files"]:
        data=read(guarded(Path(row["path"])))
        if len(data)!=row["bytes"] or sha(data)!=row["sha256"]:raise ValueError("NativeMirFrozenBytes")
    sources={name:read(guarded(Path(path))).decode() for name,path in config["selected"].items()}
    fields=nominal_fields(sources["built_nominal"])
    remaining={kind:optimized_calls(sources["optimized_"+kind],kind) for kind in ['nominal','enum']}
    pair=sources['optimized_pair']
    forwarders=["inlined std::cmp::impls::<impl PartialEq for &Arc<NominalInfo>>::eq","inlined <Arc<NominalInfo> as PartialEq>::eq","inlined std::ptr::eq::<alloc::sync::ArcInner<NominalInfo>>"]
    if any(label not in pair for label in forwarders) or calls(pair)!=['<NominalInfo as PartialEq>::eq']:raise ValueError("NativePairCalleeCoverage")
    controls=[]
    tests=[('missing_scale',sources['built_nominal'].replace('((*_1).3:', '((*_1).2:'),'fields','NativeNominalFieldCoverage'),
        ('unknown_callee',sources['optimized_nominal'].replace('compare_bytes','unknown_compare'),'calls','NativeRemainingCalleeCoverage')]
    for label,changed,kind,reason in tests:
        try:
            if kind=='fields':nominal_fields(changed)
            else:optimized_calls(changed,'nominal')
        except ValueError as error:
            if str(error)!=reason:raise
        else:raise ValueError("NativeMirCoverageControlEscaped")
        controls.append(label+'-rejected')
    result={'format':'core038.native-equality-mir-coverage.v1','binding_sha256':CONFIG_SHA,'selected_files':len(sources),'nominal_field_read_order':fields,'remaining_calls':remaining,'pair_forwarding_and_pointer_chain_observed':True,'coverage_controls':controls,'scope':'Diagnostic field/callee coverage and frozen byte bindings only. NOT semantic mutation proofs, a MIR interpreter, native memory/view adequacy or a native certificate.','native_adequacy_proved':False,'whole_product_complete':False}
    guarded(P/"native-equality-mir-coverage001.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
if __name__=="__main__":main()
