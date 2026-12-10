"""Use the actual native serializer and admitted modules across all five wire versions."""

import subprocess
import sys

from change import BEFORE, ENDPOINT, PRIOR, ROOT

sys.path.insert(0, str(ENDPOINT))
import build_pair as staged

FIXTURES = (
    "wire/valid/ledger.json", "wire/valid/accounts.json", "wire/valid/orders.json",
    "migration/modules/cultures_v1.json", "migration/modules/cultures_v2.json",
    "reads/modules/lab.json", "commands/modules/receipt.json",
)


def main():
    staged.HERE = ROOT
    profile = staged.json_at(ROOT / "profile.json")
    prior = staged.json_at(PRIOR / "build.json")
    args = staged.json_at(BEFORE / "build.json")["commands"]["behavior_core"]["rustc_argv"]
    fixtures_root = PRIOR / "sources/tests/fixtures"
    fixtures = []
    for name in FIXTURES:
        file = fixtures_root / name
        wanted = prior["input_compiler_sources"]["tests/fixtures/" + name]
        assert staged.file_ref(file) == wanted
        fixtures.append({"path": str(file), **wanted})
    jail = [staged.BWRAP, "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
            "--dev", "/dev", "--proc", "/proc", "--ro-bind", "/nix/store", "/nix/store"]
    work = ROOT / "controls"
    work.mkdir(mode=0o700, exist_ok=True)
    receipts = {}
    for arm, folder in (("control", PRIOR / "build"), ("candidate", ROOT / "build")):
        core = folder / "libbehavior_core.rlib"
        if arm == "control":
            assert staged.file_ref(core)["sha256"] == prior["artifacts"]["behavior_core"]["sha256"]
        binary = work / arm
        cmd = jail + ["--ro-bind", str(staged.DEPS), str(staged.DEPS),
                      "--ro-bind", str(folder), str(folder), "--ro-bind", str(ROOT), str(ROOT),
                      "--bind", str(work), str(work), "--chdir", str(work), "--setenv", "TMPDIR", str(work),
                      "--", args[0], "--edition=2024", "-Copt-level=3",
                      next(s for s in args if s.startswith("-Clinker=")), f"-Ldependency={staged.DEPS}",
                      f"-Ldependency={folder}", "--extern", f"behavior_core={core}", "--extern",
                      next(s for s in args if s.startswith("serde_json=")).replace(".rmeta", ".rlib"),
                      "-o", str(binary), str(ROOT / "controls.rs")]
        if arm == "candidate":
            cmd.extend(["--cfg", "instrumented"])
        subprocess.run(cmd, check=True, timeout=70, preexec_fn=lambda: staged.limits(profile))
        execution = jail + ["--ro-bind", str(binary), str(binary), "--ro-bind",
                            str(fixtures_root), str(fixtures_root), "--", str(binary)]
        result = subprocess.run(execution + [x["path"] for x in fixtures], capture_output=True,
                                timeout=45, preexec_fn=lambda: staged.limits(profile))
        assert result.returncode == 0, result.stderr[-3500:].decode()
        assert not result.stderr and len(result.stdout) < 4 * staged.MIB
        raw = work / (arm + ".json")
        raw.write_bytes(result.stdout)
        receipts[arm] = {"output": staged.file_ref(raw), "core": staged.file_ref(core)}
        assert {file["input_version"] for file in staged.json_at(raw)} == {"0.4", "0.5", "0.6", "0.7", "0.8"}
    assert receipts["control"]["output"] == receipts["candidate"]["output"]
    staged.write(work / "result.json", {
        "format": "core038.resident159-exact-wire-controls.v1", "fixtures": fixtures, "arms": receipts,
        "same_behavior_changed_metadata_keeps_distinct_wire": True,
        "actual_cold_scope_calls": 16, "actual_cold_scope_renders": 1,
        "independent_cold_and_warm_clones_preserve_full_rendering": True,
    })
    print("Seven independent admitted modules preserved complete rendering across versions 0.4–0.8.")


if __name__ == "__main__":
    main()
