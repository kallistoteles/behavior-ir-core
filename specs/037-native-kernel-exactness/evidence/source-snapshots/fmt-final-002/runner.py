"""037 admission only; process/storage supervision is unchanged recorder.V2Runner."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import time
R = Path(__file__).absolute().parents[2]
F = R / "specs/037-native-kernel-exactness"
P = Path("/var/tmp/behavior-ir-core036-v2/w037")
sys.path.insert(0, str(R / "experiments/transition-study036"))
from native_accessor_source_canary_v2 import guard_owned_path, _unlinked_parents
from recorder import V2Runner
PROFILE_SHA = "7641a684ac7c8479559be505dc1b1a6dd1381c9b2ab2a7ba79598ccd347971fd"
def guarded(path):
    path = guard_owned_path(Path(path))
    _unlinked_parents(path)
    return path
def read(path):
    path = guarded(path)
    if path.stat().st_size > 32 * 1024**2: raise ValueError("ReceiptLimit")
    return path.read_bytes()
def validate_profile(profile):
    raw = read(F / "inputs/profile.json")
    if hashlib.sha256(raw).hexdigest() != PROFILE_SHA: raise ValueError("ProfileIdentity")
    expected = json.loads(raw)
    if profile != expected: raise ValueError("ProfileMismatch")
    for ref in profile["inputs"]:
        if ref["root_id"] != "repository": raise ValueError("ReferenceRoot")
        path = Path(ref["path"])
        if path.is_absolute() or ".." in path.parts: raise ValueError("ReferenceEscape")
        data = read(R/path)
        if len(data) != ref["bytes"] or hashlib.sha256(data).hexdigest() != ref["sha256"]:
            raise ValueError("InputIdentity")
    for name in ("cache", "temporary", "artifacts"):
        path = guarded(profile["roots"][name]); st = path.stat()
        if not path.is_dir() or st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise ValueError("OwnedRoot")
    return copy.deepcopy(profile)
def allocation_check():
    a = json.loads(read(F/"inputs/allocation.json"))
    mono = time.monotonic_ns()
    if mono < a["clock_sample_monotonic_ns"]: raise ValueError("AllocationClockChanged")
    elapsed = max(time.time() - a["goal_created_utc_seconds"],
        (a["clock_sample_utc_ns"] - a["goal_created_utc_seconds"]*10**9 + mono - a["clock_sample_monotonic_ns"])/10**9)
    if elapsed < 0 or elapsed >= min(a["engineering_cap_seconds"], a["tooling_cap_seconds"]):
        raise ValueError("CumulativeGateAllocationExceeded")
class GateRunner37(V2Runner):
    def __init__(self):
        allocation_check()
        self.profile = validate_profile(json.loads(read(F/"inputs/profile.json")))
        self.limits = self.profile["limits"]
        self.roots = {k: Path(v) for k,v in self.profile["roots"].items()}
        self.started_ns = time.monotonic_ns()
        self.boot_id = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        self.shared_paths = ()
        self.control_paths = (R/"experiments/kernel037", F/"inputs", F/"contracts")
        for path in self.control_paths: guarded(path)
        self.artifact_store = None
        self.growth = self._growth
        self.free_volumes = self._free
        self.growth_scope = "registered_actual_roots"
        self.free_scope = "actual_registered_volumes"
    def run(self, *args, **kwargs):
        allocation_check()
        kwargs.setdefault("file_limit_bytes", 128*1024**2)
        return super().run(*args, **kwargs)
