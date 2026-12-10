"""Rebuild Verify, Store and linked consumers against the same pinned Stage 157 Core."""

import json
import os
from pathlib import Path
import sys
import urllib.request

from change import AFFECTED, ENDPOINT, MEMO, PRIOR, ROOT, once

sys.path.insert(0, str(ENDPOINT))
import build_pair as staged

SOURCES = ROOT / "sources"
BUILD = ROOT / "build"
HARNESS = ROOT / "harness"
PROFILE = staged.json_at(ROOT / "profile.json")


def upstream():
    url = "https://api.github.com/repos/kallistoteles/behavior-ir-core/git/commits/" + PROFILE["base_commit"]
    req = urllib.request.Request(url, headers={"User-Agent": "core-qualification"})
    with urllib.request.urlopen(req, timeout=14) as response:
        raw = response.read(staged.MIB + 1)
    assert len(raw) <= staged.MIB
    result = json.loads(raw)
    assert result["sha"] == PROFILE["base_commit"] and result["tree"]["sha"] == PROFILE["base_tree"]
    return result


def stage_sources(prior):
    observed = {}
    for rel, original in prior["original_inputs"].items():
        src = PRIOR / "sources" / rel
        expected = prior["changes"].get(rel, original)
        if rel == "crates/behavior-core/src/invocation.rs":
            expected = prior["diagnostic_invocation_source"]
        assert staged.file_ref(src) == expected
        observed[rel] = expected
        dst = SOURCES / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        text = (ROOT / "candidate" / rel).read_text() if rel in AFFECTED else None
        if rel == MEMO:
            for name in ("eligible", "compute", "normalize"):
                key = {"eligible": "candidate_budget", "compute": "candidate_compute", "normalize": "candidate_memo"}[name]
                start = text.index("fn " + name + "(")
                brace = text.index("{\n", start) + 2
                text = text[:brace] + '    let _trace = crate::trace156::time("' + key + '");\n' + text[brace:]
        dst.write_bytes(src.read_bytes() if text is None else text.encode())
    return observed


def main():
    staged.HERE = ROOT
    free = os.statvfs(ROOT)
    assert free.f_bavail * free.f_frsize >= PROFILE["minimum_initial_tmpfs_bytes"]
    code = upstream()
    prior = staged.json_at(PRIOR / "build.json")
    source = staged.json_at(PRIOR / "source-commit.json")
    assert source["parent"] == prior["base_commit"] and source["sha"] == code["sha"]
    for folder in (SOURCES, BUILD, HARNESS):
        folder.mkdir(mode=0o700, exist_ok=True)
    inputs = stage_sources(prior)
    for name, want in prior["harness"].items():
        path = PRIOR / "harness" / name
        assert staged.file_ref(path) == want
        (HARNESS / name).write_bytes(path.read_bytes())
    core = Path(prior["artifacts"]["behavior_core"]["path"])
    assert staged.file_ref(core) == {k: prior["artifacts"]["behavior_core"][k] for k in ("bytes", "sha256")}
    current_core = BUILD / core.name
    current_core.write_bytes(core.read_bytes())
    artifacts = {"behavior_core": {"path": str(current_core), **staged.file_ref(current_core)}}
    commands = {}
    for name in ("behavior_verify", "behavior_store", "behavior_engine", "behavior_models", "candidate_endpoint079"):
        previous = prior["commands"][name]
        args = [s.replace(str(PRIOR / "build"), str(BUILD)) if str(PRIOR / "build") in s else s
                for s in previous["rustc_argv"]]
        args = [s.replace("resident157_", "resident158_") if s.startswith("-Cmetadata=") else s for s in args]
        manifest = Path(previous["env"]["CARGO_MANIFEST_DIR"])
        if manifest.is_relative_to(PRIOR):
            manifest = ROOT / manifest.relative_to(PRIOR)
        old_source = next(i for i, s in enumerate(args) if s.endswith(".rs"))
        args[old_source] = str(HARNESS / "main.rs" if name == "candidate_endpoint079" else manifest / "src/lib.rs")
        artifact = Path(args[args.index("-o") + 1])
        assert artifact.parent == BUILD
        env = {**previous["env"], "CARGO_MANIFEST_DIR": str(manifest)}
        commands[name] = staged.execute(BUILD, SOURCES, HARNESS, name, args, env, PROFILE)
        artifacts[name] = {"path": str(artifact), **staged.file_ref(artifact)}
        print(name, commands[name]["elapsed_ns"], artifacts[name]["sha256"], flush=True)
    staged.guard(PROFILE)
    staged.write(ROOT / "build.json", {
        "base_commit": code["sha"], "base_tree": code["tree"]["sha"], "artifacts": artifacts,
        "commands": commands, "input_compiler_sources": inputs,
        "changes": {rel: staged.file_ref(ROOT / "candidate" / rel) for rel in AFFECTED},
        "compiled_changes": {rel: staged.file_ref(SOURCES / rel) for rel in AFFECTED},
        "harness": prior["harness"], "unchanged_core_binary": artifacts["behavior_core"]["sha256"],
    })


if __name__ == "__main__":
    main()
