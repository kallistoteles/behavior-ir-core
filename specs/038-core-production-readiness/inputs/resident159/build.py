"""Rebuild all linked release libraries from the exact Stage 158 compiler inputs."""

import os
from pathlib import Path
import sys

from change import AFFECTED, BEFORE, ENDPOINT, PRIOR, ROOT, SERIALIZE, baseline, diagnostic, once

sys.path.insert(0, str(ENDPOINT))
import build_pair as staged

SOURCES = ROOT / "sources"
BUILD = ROOT / "build"
HARNESS = ROOT / "harness"
PROFILE = staged.json_at(ROOT / "profile.json")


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
            dst.write_text(diagnostic(data) if rel == SERIALIZE else data)
        else:
            dst.write_bytes(src.read_bytes())
    return observed


def harness(prior):
    for name, want in prior["harness"].items():
        path = PRIOR / "harness" / name
        assert staged.file_ref(path) == want
        (HARNESS / name).write_bytes(path.read_bytes())
    file = HARNESS / "main.rs"
    text = once(file.read_text(), "    let mut operation_traces=vec![];",
                "    let mut module_wire=vec![]; let mut operation_traces=vec![];")
    text = once(text, "        behavior_store::trace156::begin();let started=Instant::now();",
                """        let wire_before=behavior_core::serialize::resident159_wire();
        behavior_store::trace156::begin();let started=Instant::now();""")
    text = once(text, "        assert_eq!(forwarded.get(),if handoff",
                """        let wire_after=behavior_core::serialize::resident159_wire();
        module_wire.push([wire_after.0-wire_before.0,wire_after.1-wire_before.1]);
        assert_eq!(forwarded.get(),if handoff""")
    text = once(text, '    println!("forwarded_transition_count={}",forwarded.get());',
                '    println!("resident159_wire={}",serde_json::to_string(&module_wire)?);\n'
                '    println!("forwarded_transition_count={}",forwarded.get());')
    file.write_text(text)


def main():
    staged.HERE = ROOT
    available = os.statvfs(ROOT)
    assert available.f_bavail * available.f_frsize >= PROFILE["minimum_initial_tmpfs_bytes"]
    code = baseline()
    prior = staged.json_at(PRIOR / "build.json")
    prev_core = staged.json_at(BEFORE / "build.json")
    source = staged.json_at(PRIOR / "source-commit.json")
    assert source["parent"] == prior["base_commit"] and source["sha"] == code["sha"]
    for folder in (SOURCES, BUILD, HARNESS):
        folder.mkdir(mode=0o700, exist_ok=True)
    inputs = stage_sources(prior)
    harness(prior)
    artifacts = {}
    commands = {}
    for name in ("behavior_core", "behavior_verify", "behavior_store", "behavior_engine",
                 "behavior_models", "candidate_endpoint079"):
        previous = (prev_core if name == "behavior_core" else prior)["commands"][name]
        old_root = BEFORE if name == "behavior_core" else PRIOR
        args = [s.replace(str(old_root / "build"), str(BUILD)) if str(old_root / "build") in s else s
                for s in previous["rustc_argv"]]
        args = ["-Cmetadata=resident159_" + name if s.startswith("-Cmetadata=") else s for s in args]
        manifest = Path(previous["env"]["CARGO_MANIFEST_DIR"])
        if manifest.is_relative_to(old_root):
            manifest = ROOT / manifest.relative_to(old_root)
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
        "harness": {name: staged.file_ref(HARNESS / name) for name in prior["harness"]},
    })


if __name__ == "__main__":
    main()
