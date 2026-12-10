"""Compare the native validator, exact encoded charge and production budget predicate."""

import subprocess
import sys

from change import ENDPOINT, MEMO, PRIOR, ROOT

sys.path.insert(0, str(ENDPOINT))
import build_pair as staged


def main():
    staged.HERE = ROOT
    profile = staged.json_at(ROOT / "profile.json")
    prior = staged.json_at(PRIOR / "build.json")
    args = prior["commands"]["behavior_verify"]["rustc_argv"]
    source = (ROOT / "candidate" / MEMO).read_text()
    start = source.index("struct Budget(")
    end = source.index("fn compute(", start)
    extracted = ROOT / "extracted_budget.rs"
    extracted.write_text(source[start:end])
    work = ROOT / "controls"
    work.mkdir(mode=0o700, exist_ok=True)
    jail = [staged.BWRAP, "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
            "--dev", "/dev", "--proc", "/proc", "--ro-bind", "/nix/store", "/nix/store"]
    outputs = {}
    libraries = {}
    for arm, build in (("control", PRIOR / "build"), ("candidate", ROOT / "build")):
        target = work / arm
        verify = build / "libbehavior_verify.rlib"
        core = build / "libbehavior_core.rlib"
        libraries[arm] = {"verify": staged.file_ref(verify), "core": staged.file_ref(core)}
        if arm == "control":
            assert libraries[arm]["verify"]["sha256"] == prior["artifacts"]["behavior_verify"]["sha256"]
            assert libraries[arm]["core"]["sha256"] == prior["artifacts"]["behavior_core"]["sha256"]
        compile_test = jail + ["--ro-bind", str(staged.DEPS), str(staged.DEPS),
                               "--ro-bind", str(build), str(build), "--ro-bind", str(ROOT), str(ROOT),
                               "--bind", str(work), str(work), "--chdir", str(work),
                               "--setenv", "TMPDIR", str(work), "--", args[0], "--edition=2024",
                               "-Copt-level=3", next(s for s in args if s.startswith("-Clinker=")),
                               f"-Ldependency={staged.DEPS}", f"-Ldependency={build}", "--extern",
                               f"behavior_verify={verify}", "--extern", f"behavior_core={core}", "--extern",
                               next(s for s in args if s.startswith("serde_json=")).replace(".rmeta", ".rlib"),
                               "-o", str(target), str(ROOT / "controls.rs")]
        if arm == "candidate":
            compile_test.extend(["--cfg", "budget_fast"])
        subprocess.run(compile_test, check=True, timeout=70, preexec_fn=lambda: staged.limits(profile))
        for key, start_pos in (("n256-h8", 8), ("n256-h128", 128)):
            expected = staged.json_at(ENDPOINT / "runs" / (key + ".products.json"))
            case_dir = ENDPOINT / "runs/journal" / key
            for sample in (1, 2):
                name = f"journal/journal-{start_pos+sample:020}.json"
                fixture = case_dir / name
                assert staged.file_ref(fixture) == expected[name]
                cmd = jail + ["--ro-bind", str(target), str(target), "--ro-bind", str(case_dir), str(case_dir),
                              "--", str(target), str(fixture)]
                observed = subprocess.run(cmd, check=False, capture_output=True, timeout=30,
                                          preexec_fn=lambda: staged.limits(profile))
                assert observed.returncode == 0, observed.stderr[-4000:].decode()
                assert len(observed.stdout) < staged.MIB
                path = work / f"{arm}-{key}-{sample}.json"
                path.write_bytes(observed.stdout)
                decoded = staged.json_at(path)
                assert len(decoded["governance"]) == 25 and len(decoded["decisions"]) >= 70
                outputs[(arm, key, sample)] = {"fixture": expected[name], "outputs": staged.file_ref(path),
                                               "candidates": len(decoded["governance"]),
                                               "decisions": len(decoded["decisions"])}
    for (arm, key, sample), row in outputs.items():
        if arm == "control":
            assert row == outputs[("candidate", key, sample)]
    staged.write(work / "result.json", {
        "format": "core038.resident160-governance-wire-controls.v1", "libraries": libraries,
        "fixtures": [{"case": key, "sample": sample, **row}
                     for (arm, key, sample), row in outputs.items() if arm == "control"],
        "exact_production_budget_predicate": staged.file_ref(extracted),
        "same_candidate_ids_encodings_cutoff_and_errors": True,
        "borrowed_and_owned_decision_errors_match": True,
    })
    print("Four retained claims matched across releases. Budget boundary, codecs and decision controls passed.")


if __name__ == "__main__":
    main()
