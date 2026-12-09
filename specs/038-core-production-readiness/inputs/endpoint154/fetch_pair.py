"""Populate exact release-only source inputs for the paired diagnostic."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
import io
import json
import os
from pathlib import Path, PurePosixPath
import resource
import tarfile
from urllib.request import Request,urlopen

HERE=Path(__file__).absolute().parent
MIB=1024**2
REPO="https://api.github.com/repos/kallistoteles/behavior-ir-core/"
TAR="https://codeload.github.com/kallistoteles/behavior-ir-core/tar.gz/"
PROTECT={"parameters.bin","compression_prover_key.bin","core.mir","feature-before038.json"}
CRATES={"behavior-core","behavior-verify","behavior-store","behavior-engine"}

def read(url, cap):
    with urlopen(Request(url,headers={"User-Agent":"behavior-ir-source-verification"}),timeout=30) as f:
        data=f.read(cap+1)
    assert len(data)<=cap
    return data

def allowed(path):
    if path.is_absolute() or any(p in PROTECT or p in ("..",".") for p in path.parts):
        return False
    if str(path) in ("Cargo.toml","Cargo.lock"):
        return True
    if str(path) in {
        "tests/fixtures/reads/modules/lab.json",
        "tests/fixtures/wire/valid/ledger.json",
        "tests/fixtures/wire/valid/accounts.json",
        "tests/fixtures/wire/valid/orders.json",
        "tests/fixtures/migration/modules/cultures_v1.json",
        "tests/fixtures/migration/modules/cultures_v2.json",
        "tests/fixtures/migration/valid/cultures_v1_to_v2.json",
        "tests/fixtures/commands/modules/receipt.json",
    }:
        return True
    p=path.parts
    return len(p)>=3 and p[0]=="crates" and p[1] in CRATES and (
        (p[2]=="Cargo.toml" and len(p)==3) or (p[2]=="src" and path.suffix==".rs")
    )

def get_arm(row):
    name,pin=row
    root=HERE/"sources"/name
    root.mkdir(exist_ok=True,parents=True)
    identity=json.loads(read(REPO+"git/commits/"+pin["commit"],512*1024))
    assert identity["tree"]["sha"]==pin["tree"]
    graph=json.loads(read(REPO+"git/trees/"+pin["tree"]+"?recursive=1",4*MIB))
    assert graph["sha"]==pin["tree"] and not graph["truncated"]
    files={}
    for entry in graph["tree"]:
        path=PurePosixPath(entry["path"])
        assert not PROTECT.intersection(path.parts)
        if not allowed(path):
            continue
        assert entry["type"]=="blob" and entry["mode"]=="100644"
        assert path not in files
        files[path]=entry
    compressed=read(TAR+pin["commit"],24*MIB)
    done={}
    with tarfile.open(fileobj=io.BytesIO(compressed),mode="r:gz") as archive:
        for member in archive:
            parts=PurePosixPath(member.name).parts
            if len(parts)<2:
                continue
            path=PurePosixPath(*parts[1:])
            assert not PROTECT.intersection(path.parts)
            if path not in files:
                continue
            record=files[path]
            assert member.isfile() and path not in done and member.size==record["size"]<=2*MIB
            with archive.extractfile(member) as f:
                data=f.read(2*MIB+1)
            assert sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==record["sha"]
            target=root.joinpath(*path.parts)
            target.parent.mkdir(exist_ok=True,parents=True)
            target.write_bytes(data)
            done[path]={"bytes":len(data),"sha256":sha256(data).hexdigest(),"git_blob":record["sha"]}
    assert files.keys()==done.keys()
    return name,{"commit":pin["commit"],"tree":pin["tree"],"files":{str(k):v for k,v in sorted(done.items())}}

def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for key,n in [(resource.RLIMIT_AS,1024*MIB),(resource.RLIMIT_CPU,60),(resource.RLIMIT_FSIZE,32*MIB),
                  (resource.RLIMIT_CORE,0)]:
        resource.setrlimit(key,(n,n))
    profile=json.loads((HERE/"paired-profile.json").read_text())
    assert os.path.ismount("/dev/shm")
    f=os.statvfs(HERE)
    assert f.f_bavail*f.f_frsize>=profile["minimum_initial_tmpfs_bytes"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        arms=dict(pool.map(get_arm,profile["source_arms"].items()))
    assert arms["clean"]["files"].keys()==arms["journal"]["files"].keys()
    output={"format":"core038.endpoint154-source-pair.v1","source_arms":arms}
    (HERE/"source-pair.json").write_text(json.dumps(output,indent=2)+"\n")
    print({name:(row["commit"],len(row["files"])) for name,row in arms.items()})

if __name__=="__main__":
    main()
