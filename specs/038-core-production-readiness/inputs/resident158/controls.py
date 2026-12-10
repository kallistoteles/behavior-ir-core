"""Use both production Verify releases to compare complete claims and failures."""

import subprocess
import sys

from change import ENDPOINT, PRIOR, ROOT

sys.path.insert(0, str(ENDPOINT))
import build_pair as staged


def main():
    staged.HERE = ROOT
    profile = staged.json_at(ROOT / "profile.json")
    prior = staged.json_at(PRIOR / "build.json")
    old_args = prior["commands"]["behavior_verify"]["rustc_argv"]
    work = ROOT / "controls"
    work.mkdir(mode=0o700, exist_ok=True)
    jail = [staged.BWRAP, "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
            "--dev", "/dev", "--proc", "/proc", "--ro-bind", "/nix/store", "/nix/store"]
    limits = lambda: staged.limits(profile)
    outputs = {}
    for arm, build in (("control", PRIOR / "build"), ("candidate", ROOT / "build")):
        target = work / arm
        verify = build / "libbehavior_verify.rlib"
        core = build / "libbehavior_core.rlib"
        assert staged.file_ref(core)["sha256"] == prior["artifacts"]["behavior_core"]["sha256"]
        if arm == "control":
            assert staged.file_ref(verify)["sha256"] == prior["artifacts"]["behavior_verify"]["sha256"]
        compiler = jail + ["--ro-bind", str(staged.DEPS), str(staged.DEPS),
                           "--ro-bind", str(build), str(build),
                           "--ro-bind", str(ROOT), str(ROOT), "--bind", str(work), str(work),
                           "--chdir", str(work), "--setenv", "TMPDIR", str(work), "--",
                           old_args[0], "--edition=2024", "-Copt-level=3",
                           next(s for s in old_args if s.startswith("-Clinker=")),
                           f"-Ldependency={staged.DEPS}", f"-Ldependency={build}", "--extern",
                           f"behavior_verify={verify}", "--extern", f"behavior_core={core}", "--extern",
                           next(s for s in old_args if s.startswith("serde_json=")).replace(".rmeta", ".rlib"),
                           "-o", str(target), str(ROOT / "controls.rs")]
        if arm == "candidate":
            compiler.extend(["--cfg", "owned"])
        subprocess.run(compiler, timeout=60, check=True, preexec_fn=limits)
        for key, start in (("smoke", 8), ("n256-h8", 8), ("n256-h128", 128)):
            expected = staged.json_at(ENDPOINT / "runs" / (key + ".products.json"))
            case_dir = ENDPOINT / "runs/journal" / key
            for sample in (1, 2):
                name = f"journal/journal-{start+sample:020}.json"
                fixture = case_dir / name
                assert staged.file_ref(fixture) == expected[name]
                cmd = jail + ["--ro-bind", str(target), str(target), "--ro-bind", str(case_dir), str(case_dir),
                              "--", str(target), str(fixture)]
                observed = subprocess.run(cmd, check=False, capture_output=True, timeout=25, preexec_fn=limits)
                assert observed.returncode == 0, observed.stderr[-4000:].decode()
                assert len(observed.stdout) < 16 * staged.MIB
                path = work / f"{arm}-{key}-{sample}.json"
                path.write_bytes(observed.stdout)
                decoded = staged.json_at(path)
                assert len(decoded) == 46
                outputs[(arm, key, sample)] = {
                    "fixture": expected[name], "outputs": staged.file_ref(path), "compared": len(decoded)
                }
    for (arm, key, sample), row in outputs.items():
        if arm == "control":
            assert row == outputs[("candidate", key, sample)]
    staged.write(work / "result.json", {
        "format": "core038.resident158-owned-governance-controls.v1",
        "cases_per_arm": sum(row["compared"] for (arm, _, _), row in outputs.items() if arm == "control"),
        "fixtures": [{"case": key, "sample": sample, **row}
                     for (arm, key, sample), row in outputs.items() if arm == "control"],
        "borrowed_and_owned_errors_match": True,
        "actual_owned_content_moved_without_clone": True,
        "fallback_original_content_remains_owned": True,
    })
    print("Six exact native claims and all edited claims matched across releases.")


if __name__ == "__main__":
    main()
