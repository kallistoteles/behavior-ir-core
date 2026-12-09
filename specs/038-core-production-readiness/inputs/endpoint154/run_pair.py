"""Measure four paired cells using two separately built release endpoints."""
import filecmp
import gzip
from hashlib import sha256
import json
from math import ceil
import os
from pathlib import Path
import platform
import resource
import subprocess
from time import monotonic_ns, sleep

from build_pair import BWRAP, FORBIDDEN, HERE, MIB, file_ref, guard, json_at, owned_bytes, write

MOUNT=Path("/var/tmp/behavior-ir-core036-v2/w039/tmp")
OUT=HERE/"runs"
BUILD=HERE/"paired-build.json"
PROFILE=HERE/"paired-profile.json"
ORIGINALS=Path("/dev/shm/core038-endpoint145-matrix")
MEASUREMENT_FIELDS=("complete_ns","decode_ns","prepare_ns","commit_with_recovery_ns",
                    "delivery_ns","audit_ns","reference_ns","product_plus_audit_ns")
LIVE_FIELDS=("index","position","action","all_eight_bytes","all_eight_sha256","response_bytes",
             "response_sha256","history","exact_reply_history_record_support","affected_entities",
             "file_syncs","directory_syncs")


def limits(profile):
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for key,n in [(resource.RLIMIT_AS,profile["process_address_space_bytes"]),
                  (resource.RLIMIT_CPU,profile["case_process_cpu_seconds"]),
                  (resource.RLIMIT_FSIZE,profile["individual_file_bytes"]),
                  (resource.RLIMIT_CORE,0)]:
        resource.setrlimit(key,(n,n))


def record_file(path):
    return file_ref(path)


def endpoint_resources(pid,binary):
    pending=[pid]
    seen=set()
    while pending:
        current=pending.pop()
        assert current!=2217256 and current not in seen and len(seen)<32
        seen.add(current)
        path=Path(f"/proc/{current}")
        try:
            if (path/"cmdline").read_bytes().split(b"\0",1)[0]==os.fsencode(binary):
                fields=(path/"status").read_text().splitlines()
                return {name+"_bytes":int(next(
                    row.split()[1] for row in fields if row.startswith(name+":")))*1024
                    for name in ("VmRSS","VmHWM") if any(row.startswith(name+":") for row in fields)}
            pending.extend(int(word) for word in (path/"task"/str(current)/"children").read_text().split())
        except (FileNotFoundError,ProcessLookupError):
            continue
    return {}


def execute(profile,arm,artifact,key,phase,args):
    binary=Path(artifact["path"])
    assert file_ref(binary)=={k:artifact[k] for k in ("bytes","sha256")}
    cmd=[BWRAP,"--unshare-all","--die-with-parent","--new-session","--clearenv",
         "--dev","/dev","--proc","/proc","--ro-bind","/nix/store","/nix/store",
         "--ro-bind",str(binary),str(binary),"--bind",str(OUT/arm),str(MOUNT),
         "--chdir",str(MOUNT),"--setenv","TZ","UTC","--setenv","TMPDIR",str(MOUNT),
         "--setenv","CORE141_PATH","handoff","--",str(binary),phase,str(MOUNT/key)]
    cmd+=list(map(str,args))
    tag=f"{key}.{arm}.{phase}"
    stdout=OUT/(tag+".stdout")
    stderr=OUT/(tag+".stderr")
    started=monotonic_ns()
    wall=profile["case_process_wall_seconds"]*10**9
    peak=owned_bytes(HERE)
    endpoint_peak={}
    stop=None
    with stdout.open("xb") as out,stderr.open("xb") as err:
        proc=subprocess.Popen(cmd,stdout=out,stderr=err,stdin=subprocess.DEVNULL,
                              preexec_fn=lambda:limits(profile))
        try:
            while proc.poll() is None:
                guard(profile)
                peak=max(peak,owned_bytes(HERE))
                for name,value in endpoint_resources(proc.pid,binary).items():
                    endpoint_peak[name]=max(endpoint_peak.get(name,0),value)
                if monotonic_ns()-started>wall:
                    raise RuntimeError(f"{tag} exceeded its wall limit")
                sleep(0.7)
            if proc.returncode:
                raise RuntimeError(f"{tag} exited {proc.returncode}")
        except BaseException as ex:
            stop=f"{type(ex).__name__}: {ex}"
            raise
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)
            record={"argv":cmd,"exit_code":proc.returncode,"stop_reason":stop,
                    "elapsed_ns":monotonic_ns()-started,"peak_observed_owned_bytes":peak,
                    "sampled_endpoint_memory":endpoint_peak,
                    "stdout":record_file(stdout),"stderr":record_file(stderr)}
            write(OUT/(tag+".json"),record)
            if stop:
                print(tag,stop,stderr.read_bytes()[-2000:].decode(errors="replace"),flush=True)
    guard(profile)
    print(tag,f"{record['elapsed_ns']/1e9:.2f} s",flush=True)
    return record


def quantile(rows,field,percent):
    return sorted(row[field] for row in rows)[ceil(len(rows)*percent/100)-1]


def products(root):
    entries={}
    exclude={"result.json","restart-result.json"}
    for folder,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=sorted(x for x in dirs if x not in FORBIDDEN)
        for sub in dirs:
            assert not (Path(folder)/sub).is_symlink()
        for name in sorted(files):
            assert name not in FORBIDDEN
            path=Path(folder)/name
            relative=path.relative_to(root).as_posix()
            if relative in exclude:
                continue
            entries[relative]=record_file(path)
    return entries


def inspect(root,config,stdout):
    n,h,warmup,count=config
    measured=json_at(root/"result.json")
    restarted=json_at(root/"restart-result.json")
    contract=json_at(root/"restart-contract.json")
    assert [measured[k] for k in ("population","initial_history","warmup","sample_count")]==config
    assert measured["full_original_eight_observations"] and not measured["debug_assertions"]
    assert measured["samples"]==measured["all_samples"][warmup:]
    assert len(measured["samples"])==count and len(measured["all_samples"])==warmup+count
    assert contract["head"]==measured["final_history"]==restarted["history"]
    assert contract["response_sha256"]==restarted["response_sha256"]
    assert file_ref(root/"responses/restarted.json")["sha256"]==restarted["response_sha256"]
    assert restarted["exact_original_response"] and restarted["no_append"]
    assert f"forwarded_transition_count={h+warmup+count}\n" in stdout
    assert quantile(measured["samples"],"complete_ns",50)==measured["p50_ns"]
    assert quantile(measured["samples"],"complete_ns",95)==measured["p95_ns"]
    for i,row in enumerate(measured["all_samples"]):
        assert row["index"]==i and row["position"]==h+i+1 and row["history"]["position"]==h+i+1
        assert row["action"]==("finish" if i%2==0 else "activate")
        assert row["exact_reply_history_record_support"] and row["affected_entities"]==1
        assert row["file_syncs"]==row["directory_syncs"]==1
        assert row["product_plus_audit_ns"]==row["complete_ns"]+row["audit_ns"]
        assert row["total_with_reference_ns"]==row["product_plus_audit_ns"]+row["reference_ns"]
        assert sum(row[key] for key in MEASUREMENT_FIELDS[1:5])<=row["complete_ns"]
        ref={k:row["response_"+k] for k in ("bytes","sha256")}
        assert file_ref(root/"responses"/f"response-{i:04}.json")==ref
        for arm in ("actual","reference"):
            path=root/"observations"/f"{arm}-{i:04}.json.gz"
            with gzip.open(path,"rb") as stream:
                raw=stream.read(32*MIB+1)
            assert len(raw) <= 32*MIB and len(raw)==row["all_eight_bytes"]
            assert sha256(raw).hexdigest()==row["all_eight_sha256"]
    stats={"p50_ns":measured["p50_ns"],"p95_ns":measured["p95_ns"],
           "phase_p50_ns":{key:quantile(measured["samples"],key,50) for key in MEASUREMENT_FIELDS[1:]},
           "history_acquisition_ns":measured["history_acquisition_ns"],
           "establishment_ns":measured["establishment_ns"],"cold_process_restart_ns":restarted["native_ns"],
           "amortization":measured["amortization"],"end":measured["final_history"],
           "raw_timing":file_ref(root/"result.json"),"raw_restart":file_ref(root/"restart-result.json"),
           "no_append":True}
    return measured,stats


def historical_products():
    input_path=ORIGINALS/"result.json"
    old=json_at(input_path)
    assert old["status"]=="passed_diagnostic" and old["external_archive_unchanged"]
    by_cell={}
    for row in old["cells"]:
        case=row["case"]
        assert case in {"n2-h8","n256-h8","n2-h128","n256-h128"}
        path=ORIGINALS/(case+"-originals.json.gz")
        binding={k:row["originals"][k] for k in ("bytes","sha256")}
        assert str(path)==row["originals"]["path"] and file_ref(path)==binding
        with gzip.open(path,"rb") as stream:
            raw=stream.read(2*MIB+1)
        assert len(raw)<=2*MIB
        expected=json.loads(raw)
        assert expected["archive"]==old["archive"] and expected["case"]==case
        files={}
        for entry in expected["files"]:
            name=entry["name"]
            rel=Path(name)
            assert not rel.is_absolute() and ".." not in rel.parts
            assert not FORBIDDEN.intersection(rel.parts) and name not in files
            files[name]={k:entry[k] for k in ("bytes","sha256")}
        assert len(files)==row["exact_files"]
        assert sum(entry["bytes"] for entry in files.values())==row["exact_bytes"]
        by_cell[case]=(files,binding)
    assert len(by_cell)==4
    return by_cell,file_ref(input_path)


def cell(profile,artifacts,key,config,order,originals=None):
    n,h,warmup,count=config
    observations={}
    rows={}
    manifests={}
    for arm in order:
        ran=execute(profile,arm,artifacts[arm],key,"run",config)
        restarted=execute(profile,arm,artifacts[arm],key,"restart",[])
        root=OUT/arm/key
        observed,summary=inspect(root,config,(OUT/f"{key}.{arm}.run.stdout").read_text())
        observations[arm]=[[r[k] for k in LIVE_FIELDS] for r in observed["all_samples"]]
        manifests[arm]=products(root)
        rows[arm]={**summary,"run":ran,"restart":restarted}
    assert observations["clean"]==observations["journal"]
    clean=manifests["clean"];journal=manifests["journal"]
    assert set(clean)==set(journal)
    differences=[k for k in clean if clean[k]!=journal[k]]
    assert not differences,differences[:12]
    for name in clean:
        assert filecmp.cmp(OUT/"clean"/key/name,OUT/"journal"/key/name,shallow=False),name
    if originals is not None:
        expected,binding=originals
        assert set(clean)==set(expected),set(clean)^set(expected)
        different_from_reference=[k for k in clean if clean[k]!=expected[k]]
        assert not different_from_reference,different_from_reference[:12]
    manifest=OUT/(key+".products.json")
    write(manifest,clean)
    result={"cell":key,"config":config,"order":order,"arms":rows,"exact_files":len(clean),
            "exact_bytes":sum(row["bytes"] for row in clean.values()),
            "exact_manifest":file_ref(manifest),"all_eight_exact":True,
            "source_level_match":True,"fresh_process_no_append":True}
    if originals is not None:
        result["matches_stage145_archived_originals"]=True
        result["stage145_archived_original_manifest"]=binding
    write(OUT/(key+".paired.json"),result)
    print(f"{key} exact products {len(clean)}, p50/p95 ns "+
          ", ".join(f"{arm} {rows[arm]['p50_ns']}/{rows[arm]['p95_ns']}" for arm in order),flush=True)
    return result


def main():
    profile=json_at(PROFILE)
    build=json_at(BUILD)
    assert build["build_succeeded"] and build["sources"]==profile["source_arms"]
    artifacts={k:v["artifacts"]["candidate_endpoint079"] for k,v in build["release_arms"].items()}
    assert artifacts["clean"]["sha256"]!=artifacts["journal"]["sha256"]
    guard(profile)
    assert os.statvfs(HERE).f_bavail * os.statvfs(HERE).f_frsize>=profile["minimum_initial_tmpfs_bytes"]
    OUT.mkdir(mode=0o700)
    for name in artifacts:
        (OUT/name).mkdir(mode=0o700)
    cpu_info=Path("/proc/cpuinfo").read_text()
    cpu_model=next(row.split(":",1)[1].strip() for row in cpu_info.splitlines() if row.startswith("model name"))
    originals,original_receipt=historical_products()
    result={"format":"core038.endpoint154-paired-diagnostic.v1","scope":profile["scope"],
            "profile":file_ref(PROFILE),"controller":file_ref(Path(__file__)),
            "bound_build":file_ref(BUILD),"stage145_original_receipt":original_receipt,"source_arms":profile["source_arms"],"binary_arms":artifacts,
            "host":{"system":platform.system(),"kernel":platform.release(),"machine":platform.machine(),
                    "cpu_model":cpu_model,"affinity":[min(os.sched_getaffinity(0))],"filesystem":"tmpfs"},
            "status":"running","production_acceptance":False,"cells":[]}
    write(OUT/"result.json",result)
    try:
        result["smoke"]=cell(profile,artifacts,"smoke",profile["smoke"],["clean","journal"])
        write(OUT/"result.json",result)
        for n,h,*order in profile["cells"]:
            config=[n,h,profile["warmup_operations"],profile["measured_operations_per_cell"]]
            key=f"n{n}-h{h}"
            result["cells"].append(cell(profile,artifacts,key,config,order,originals[key]))
            write(OUT/"result.json",result)
        result["status"]="passed_diagnostic"
    except BaseException as ex:
        result["status"]="incomplete"
        result["failure"]=f"{type(ex).__name__}: {ex}"
        raise
    finally:
        write(OUT/"result.json",result)
        print(result["status"],flush=True)


if __name__=="__main__":
    main()
