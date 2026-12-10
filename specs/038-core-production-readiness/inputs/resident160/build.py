"""Rebuild the four edited files into the exact linked Stage 159 release."""

import os
from pathlib import Path
import sys

from change import AFFECTED, ENDPOINT, MEMO, PRIOR, ROOT, baseline, once

sys.path.insert(0, str(ENDPOINT))
import build_pair as staged

SOURCES = ROOT / "sources"
BUILD = ROOT / "build"
HARNESS = ROOT / "harness"
PROFILE = staged.json_at(ROOT / "profile.json")


def diagnostic_memo(text):
    for fn, tag in (("eligible", "candidate_budget"), ("compute", "candidate_compute"),
                    ("normalize", "candidate_memo")):
        start = text.index("fn " + fn + "(")
        place = text.index("{\n", start) + 2
        text = text[:place] + f'    let _trace = crate::trace156::time("{tag}");\n' + text[place:]
    return once(text, "        return bytes <= MAX_ENCODED_BYTES;",
                """        let _fast = crate::trace156::time("candidate_budget_fast");
        return bytes <= MAX_ENCODED_BYTES;""")


def stage_sources(prior):
    observed = {}
    for rel, original in prior["input_compiler_sources"].items():
        src = PRIOR / "sources" / rel
        expected = prior["compiled_changes"].get(rel, original)
        assert staged.file_ref(src) == expected
        observed[rel] = expected
        dst = SOURCES / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if rel in AFFECTED:
            data = (ROOT / "candidate" / rel).read_text()
            dst.write_text(diagnostic_memo(data) if rel == MEMO else data)
        else:
            dst.write_bytes(src.read_bytes())
    return observed


def main():
    staged.HERE = ROOT
    available = os.statvfs(ROOT)
    assert available.f_bavail * available.f_frsize >= PROFILE["minimum_initial_tmpfs_bytes"]
    code = baseline()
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
    artifacts = {}
    commands = {}
    for name in ("behavior_core", "behavior_verify", "behavior_store", "behavior_engine",
                 "behavior_models", "candidate_endpoint079"):
        previous = prior["commands"][name]
        args = [s.replace(str(PRIOR / "build"), str(BUILD)) if str(PRIOR / "build") in s else s
                for s in previous["rustc_argv"]]
        args = ["-Cmetadata=resident160_" + name if s.startswith("-Cmetadata=") else s for s in args]
        manifest = Path(previous["env"]["CARGO_MANIFEST_DIR"])
        if manifest.is_relative_to(PRIOR):
            manifest = ROOT / manifest.relative_to(PRIOR)
        source_index = next(i for i, s in enumerate(args) if s.endswith(".rs"))
        args[source_index] = str(HARNESS / "main.rs" if name == "candidate_endpoint079" else manifest / "src/lib.rs")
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
        "harness": prior["harness"],
    })


if __name__ == "__main__":
    main()
