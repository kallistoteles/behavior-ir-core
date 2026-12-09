"""Cross-check exact governance outputs and actual native ordered-reuse guards."""
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).absolute().parent
OLD=Path("/dev/shm/core038-endpoint154-inputs")
sys.path.insert(0,str(OLD))
import build_pair as staged

profile=staged.json_at(ROOT/"profile.json")
staged.HERE=ROOT
original=staged.json_at(OLD/"paired-build.json")["release_arms"]["journal"]
candidate=staged.json_at(ROOT/"build.json")
src=(ROOT/"candidate/crates/behavior-core/src/invocation.rs").read_text()
a=src.index("fn reuse_evaluated_identities(")
b=src.index("/// Invoke at a validated explicit snapshot",a)
(ROOT/"expanded_reuse.rs").write_text(src[a:b])
work=ROOT/"controls"
work.mkdir(mode=0o700)
expected=staged.json_at(OLD/"runs/smoke.products.json")
case_dir=OLD/"runs/journal/smoke"
controls={}
for mode,release in (("control",original),("candidate",candidate)):
    arts=release["artifacts"]
    verify=Path(arts["behavior_verify"]["path"])
    core=Path(arts["behavior_core"]["path"])
    for actual,name in ((verify,"behavior_verify"),(core,"behavior_core")):
        v=arts[name]
        assert staged.file_ref(actual)=={k:v[k] for k in ("bytes","sha256")}
    assert verify.parent==core.parent
    args=original["commands"]["behavior_verify"]["rustc_argv"]
    compiler=args[0]
    target=work/("probe-"+mode)
    jail=[staged.BWRAP,"--unshare-all","--die-with-parent","--new-session","--clearenv","--dev","/dev","--proc","/proc",
          "--ro-bind","/nix/store","/nix/store"]
    build=jail+["--ro-bind",str(staged.DEPS),str(staged.DEPS),"--ro-bind",str(verify.parent),str(verify.parent),
               "--ro-bind",str(ROOT),str(ROOT),"--bind",str(work),str(work),"--chdir",str(work),"--setenv","TMPDIR",str(work),
               "--",compiler,"--edition=2024",str(ROOT/"controls.rs"),"-Copt-level=3",
               next(v for v in args if v.startswith("-Clinker=")),f"-Ldependency={staged.DEPS}",f"-Ldependency={verify.parent}",
               "--extern",f"behavior_verify={verify}","--extern",f"behavior_core={core}","--extern",
               "serde_json="+next(x.split("=",1)[1] for x in args if x.startswith("serde_json=")).replace(".rmeta",".rlib"),
               "-o",str(target)]
    if mode=="candidate":
        build+=["--cfg","probe157"]
    subprocess.run(build,check=True,timeout=60,preexec_fn=lambda:staged.limits(profile))
    for sample in (0,1):
        filenames=[f"journal/journal-{9+sample:020}.json",f"responses/response-{sample:04}.json"]
        for filename in filenames:
            assert staged.file_ref(case_dir/filename)==expected[filename]
        run=jail+["--ro-bind",str(target),str(target),"--ro-bind",str(case_dir),str(case_dir),
                 "--",str(target),*(str(case_dir/name) for name in filenames)]
        observed=subprocess.run(run,capture_output=True,check=True,timeout=20,preexec_fn=lambda:staged.limits(profile))
        assert len(observed.stdout)<4*staged.MIB and len(observed.stderr)<4096
        file=work/f"{mode}-{sample}.json"
        file.write_bytes(observed.stdout)
        output=staged.json_at(file)
        assert len(output["variants"])==37
        if mode=="candidate":
            assert observed.stderr.decode()=="retained body matched expected ids; four negative controls selected fallback\n"
        controls[(mode,sample)]={"output":staged.file_ref(file),"stderr":observed.stderr.decode(),"fixture_refs":[expected[x] for x in filenames]}
for sample in (0,1):
    assert controls[("control",sample)]["output"]==controls[("candidate",sample)]["output"]
staged.write(work/"result.json",{"format":"core038.resident157-exactness-v1","same_claims_and_errors":True,
                              "exact_ordered_reuse_guards":True,
                              "source_helper":staged.file_ref(ROOT/"expanded_reuse.rs"),
                              "rows":[{"mode":k[0],"sample":k[1],**v} for k,v in controls.items()]})
print("Two original claims, 74 edited claims and native ordered-reuse controls passed.")
