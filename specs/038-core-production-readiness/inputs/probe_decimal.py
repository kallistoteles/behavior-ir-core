"""One source-bound public consumer counterexample; no formal native claim."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tomllib

sys.dont_write_bytecode = True
R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import guarded, read

F = R / "specs/038-core-production-readiness"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")

def main():
    work = guarded(P / "representation-probes/decimal001")
    work.mkdir(parents=True, exist_ok=False)
    source = read(guarded(F / "inputs/probe_decimal.rs"))
    guarded(work / "src").mkdir()
    guarded(work / "src/main.rs").write_bytes(source)
    manifest = ('[package]\nname = "core038-native-decimal-probe"\nversion = "0.0.0"\n'
        'edition = "2024"\npublish = false\n[workspace]\nresolver = "2"\n'
        '[dependencies]\nbehavior-core = { path = ' + json.dumps(str(R / "crates/behavior-core")) +
        ' }\nserde_json = "1"\n')
    guarded(work / "Cargo.toml").write_text(manifest)
    seed = read(guarded(R / "Cargo.lock"))
    guarded(work / "Cargo.lock").write_bytes(seed)
    tools = json.loads(read(guarded(F / "inputs/tools.json")))
    cargo = tools["native"]["cargo"]["path"]
    common = ["--manifest-path", str(work / "Cargo.toml"), "--offline"]
    metadata = subprocess.run([cargo, "metadata", *common, "--format-version", "1"],
        cwd=work, capture_output=True, check=True)
    guarded(work / "metadata.json").write_bytes(metadata.stdout)
    lock = read(guarded(work / "Cargo.lock"))
    def identity(package):
        return tuple(package.get(k) for k in ["name", "version", "source", "checksum"])
    expected = {identity(p) for p in tomllib.loads(seed.decode())["package"]}
    packages = tomllib.loads(lock.decode())["package"]
    actual = {identity(p) for p in packages if p["name"] != "core038-native-decimal-probe"}
    if not actual <= expected:
        raise ValueError("DecimalProbeChangedLockedDependency")
    child = subprocess.run([cargo, "run", *common, "--locked", "--quiet"],
        cwd=work, capture_output=True, check=True)
    guarded(work / "stdout.txt").write_bytes(child.stdout)
    guarded(work / "stderr.txt").write_bytes(child.stderr)
    observed = json.loads(child.stdout)
    if observed["format"] != "core038.native-decimal-carrier-probe.v1":
        raise ValueError("DecimalProbeOutput")
    binary = guarded(Path(os.environ["CARGO_TARGET_DIR"]) / "debug/core038-native-decimal-probe")
    if binary.stat().st_size > 512 * 1024**2:
        raise ValueError("DecimalProbeBinaryLimit")
    digest = hashlib.sha256()
    with binary.open("rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    result = {"format":"core038.native-decimal-probe-subject.v1", "observed":observed,
        "source_sha256":hashlib.sha256(source).hexdigest(),
        "root_lock_sha256":hashlib.sha256(seed).hexdigest(),
        "consumer_lock_sha256":hashlib.sha256(lock).hexdigest(),
        "metadata_sha256":hashlib.sha256(metadata.stdout).hexdigest(),
        "binary":{"path":str(binary),"bytes":binary.stat().st_size,"sha256":digest.hexdigest()},
        "packages":[{"name":p[0],"version":p[1],"source":p[2],"checksum":p[3]} for p in sorted(actual, key=lambda p:(p[0],p[1]))],
        "scope":"Standalone default-feature consumer under the owned QA opt1 profile; exact workspace lock identities preserved",
        "native_correspondence":"unestablished", "endpoint_performance_acceptance":False}
    guarded(work / "result.json").write_text(json.dumps(result, sort_keys=True)+"\n")
    print(json.dumps(result, sort_keys=True))

if __name__ == "__main__":
    main()
