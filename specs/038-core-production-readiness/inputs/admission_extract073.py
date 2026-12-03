"""Actual typing-owner extraction diagnostic; no completion by generated code."""
import hashlib
import json
import os
import resource
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import guarded, read
F = R / "specs/038-core-production-readiness"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")

def main():
    name = sys.argv[1]
    if not name.isalnum(): raise ValueError("TypingExtractionName")
    # Capture the exact primary controller before plan, source or tool setup.
    # These bytes are at-run evidence, including setup failures; not a later
    # reconstruction and not semantic or proof acceptance.
    work = guarded(P / "typing-extractions" / name)
    work.mkdir(parents=True, mode=0o700, exist_ok=False)
    captured = guarded(work / "controller.py")
    with captured.open("xb") as output:
        output.write(read(Path(__file__)))
        output.flush()
        os.fsync(output.fileno())
    captured.chmod(0o600)
    for directory in [work, work.parent]:
        descriptor = os.open(directory, os.O_DIRECTORY)
        try: os.fsync(descriptor)
        finally: os.close(descriptor)
    # The pinned host delegates abort dumps to systemd-coredump (%c carries
    # RLIMIT_CORE). Bound descendant crash artifacts before invoking tools.
    # This lowers a process-local limit; global host policy is unchanged.
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    with guarded(work / "resource-limits.json").open("x") as output:
        json.dump({"core_bytes": list(resource.getrlimit(resource.RLIMIT_CORE)),
                   "scope": "Inherited child-process core limit, not a universal piped-handler policy"}, output)
        output.write("\n"); output.flush(); os.fsync(output.fileno())
    source_root = R
    source_mode = "production"
    projection = None
    production_plan = len(sys.argv) == 4 and sys.argv[2] == "--production-plan"
    if len(sys.argv) > 2 and not production_plan:
        source_root = guarded(Path(sys.argv[2])).resolve()
        source_root.relative_to(P)
        source_mode = "isolated_candidate_not_production"
        projection = json.loads(read(guarded(source_root / "candidate-subject.json")))
        for item in projection["files"]:
            if hashlib.sha256(read(guarded(source_root / item["path"]))).hexdigest() != item["candidate_sha256"]:
                raise ValueError("TypingProjectionSourceIdentity")
    config_path = guarded(Path(sys.argv[3])) if len(sys.argv) > 3 else F / "inputs/typing-extraction.json"
    config_path.resolve().relative_to(F / "inputs")
    config = json.loads(read(config_path))
    owner = config["owner"]
    data = read(guarded(R / owner["path"]))
    if len(data) != owner["bytes"] or hashlib.sha256(data).hexdigest() != owner["sha256"]:
        raise ValueError("TypingOwnerSourceIdentity")
    for destination, raw in [("plan.json", read(config_path)),
                             ("types.rs", read(guarded(source_root / owner["path"])) )]:
        with guarded(work / destination).open("xb") as output:
            output.write(raw); output.flush(); os.fsync(output.fileno())
    tools = json.loads(read(F / "inputs/tools.json"))
    for name_key in ["charon", "charon-driver", "aeneas", "cargo", "rustc"]:
        item = tools["analysis"][name_key]
        path = guarded(Path(item["path"]))
        if path.stat().st_size > 512 * 1024**2: raise ValueError("ToolBinaryLimit")
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(65536), b""): digest.update(block)
        if digest.hexdigest() != item["sha256"]: raise ValueError("TypingToolIdentity")
    env = {**os.environ, **tools["analysis_environment"], "CARGO_HOME":str(P / "cargo-home"),
        "CARGO_TARGET_DIR":str(P / "typing-target"), "CHARON_CACHE_DIR":str(P / "typing-charon-cache"),
        "TMPDIR":str(P / "tmp"), "CARGO_PROFILE_DEV_OPT_LEVEL":"1",
        "CARGO_PROFILE_DEV_DEBUG_ASSERTIONS":"true", "CARGO_PROFILE_DEV_OVERFLOW_CHECKS":"true"}
    env.update(RUST_BACKTRACE="1", CHARON_TIMINGS="1")
    # Rust nightly adds -fuse-ld=lld even for host build scripts. The old
    # bundled lld has an unavailable generic interpreter; use pinned Nix BFD.
    wrapper_dir = guarded(work / "host-tools"); wrapper_dir.mkdir()
    wrapper = guarded(wrapper_dir / "cc")
    cc = tools["native"]["cc"]["path"]
    wrapper_source = "#!/bin/sh\nexec " + json.dumps(cc) + " \"$@\" -fuse-ld=bfd\n"
    wrapper.write_text(wrapper_source); wrapper.chmod(0o700)
    env["PATH"] = str(wrapper_dir) + os.pathsep + env["PATH"]
    env["RUSTFLAGS"] = env.get("RUSTFLAGS", "") + " -C linker-flavor=gcc -C link-arg=-fuse-ld=bfd"
    env["RUSTFLAGS"] += " " + " ".join(config.get("analysis_rustflags", []))
    # Verify the adapter before compiling the actual crate. It changes only
    # physical linking, never the production Rust typing source.
    smoke_source = guarded(work / "link-smoke.rs"); smoke_source.write_text("fn main() {}\n")
    smoke_argv = [tools["analysis"]["rustc"]["path"], str(smoke_source),
        "--crate-name", "core038_link_smoke", "-C", "linker="+str(wrapper),
        "-o", str(guarded(work / "link-smoke"))]
    smoke = subprocess.run(smoke_argv, env=env, capture_output=True, timeout=60, check=False)
    guarded(work / "link-smoke.stdout.txt").write_bytes(smoke.stdout)
    guarded(work / "link-smoke.stderr.txt").write_bytes(smoke.stderr)
    if smoke.returncode: raise ValueError("TypingHostLinkSmoke")
    if projection is not None:
        preparation = subprocess.run([tools["analysis"]["cargo"]["path"], "metadata", "--offline", "--format-version", "1"],
            cwd=source_root, env=env, capture_output=True, timeout=60, check=False)
        guarded(work / "prepare-metadata.stdout.txt").write_bytes(preparation.stdout)
        guarded(work / "prepare-metadata.stderr.txt").write_bytes(preparation.stderr)
        if preparation.returncode: raise ValueError("TypingProjectionCargoPreparation")
    source_bindings = None if projection is None else [{"path":item["path"],
        "sha256":hashlib.sha256(read(guarded(source_root / item["path"]))).hexdigest()} for item in projection["files"]]
    llbc = guarded(work / "behavior_core.llbc")
    argv = [tools["analysis"]["charon"]["path"], "cargo", *config["charon_options"]]
    for root in config["roots"]: argv.extend(["--start-from", root])
    argv.extend(["--dest-file", str(llbc), "--", "--package", config["package"], "--lib", "--locked", "--offline"])
    recorded_keys = {"RUST_BACKTRACE", "CHARON_TIMINGS"} | set(tools["analysis_environment"]) | {"CARGO_HOME", "CARGO_TARGET_DIR", "CHARON_CACHE_DIR",
        "TMPDIR", "CARGO_PROFILE_DEV_OPT_LEVEL", "CARGO_PROFILE_DEV_DEBUG_ASSERTIONS",
        "CARGO_PROFILE_DEV_OVERFLOW_CHECKS", "PATH", "RUSTFLAGS"}
    subject = {"format":"core038.typing-extraction-subject.v1", "config":config,
        "config_path":str(config_path),"config_sha256":hashlib.sha256(read(config_path)).hexdigest(),
        "tools":tools["analysis"], "environment":{key:env[key] for key in sorted(recorded_keys) if key in env},
        "environment_scope":"Explicit analysis/tool/build flags and paths only; inherited host environment is not serialized.",
        "source_root":str(source_root), "source_mode":source_mode,"source_bindings":source_bindings,"projection":projection, "host_linker":{"native_cc":tools["native"]["cc"], "wrapper_source":wrapper_source,"smoke_argv":smoke_argv,"smoke_exit_code":smoke.returncode}, "native_correspondence":"unestablished"}
    guarded(work / "subject.json").write_text(json.dumps(subject, sort_keys=True)+"\n")
    probe_manifest = None
    if "dependency_probe" in config:
        if source_mode != "production": raise ValueError("DependencyProbeSourceMode")
        import tomllib
        probe = guarded(work / "dependency-probe"); probe.mkdir(); guarded(probe / "src").mkdir()
        selected = config["dependency_probe"]
        probe_source = read(guarded(F / selected["source"]))
        if hashlib.sha256(probe_source).hexdigest() != selected["sha256"]: raise ValueError("DependencyProbeSourceIdentity")
        guarded(probe / "src/lib.rs").write_bytes(probe_source)
        manifest = '[package]\nname="native-primitive-bridge"\nversion="0.0.0"\nedition="2024"\n[workspace]\nresolver="3"\n[dependencies]\nbehavior-core={path=' + json.dumps(str(R / "crates/behavior-core")) + '}\n'
        probe_manifest = guarded(probe / "Cargo.toml"); probe_manifest.write_text(manifest)
        lock = read(guarded(R / "Cargo.lock")); guarded(probe / "Cargo.lock").write_bytes(lock)
        metadata_argv = [tools["analysis"]["cargo"]["path"], "metadata", "--manifest-path", str(probe_manifest), "--offline", "--format-version", "1"]
        metadata = subprocess.run(metadata_argv, cwd=R, env=env, capture_output=True, timeout=60, check=False)
        guarded(work / "dependency-metadata.stdout.txt").write_bytes(metadata.stdout)
        guarded(work / "dependency-metadata.stderr.txt").write_bytes(metadata.stderr)
        guarded(work / "dependency-metadata.command.json").write_text(json.dumps({"argv":metadata_argv,"exit_code":metadata.returncode})+"\n")
        if metadata.returncode: raise ValueError("DependencyProbeMetadata")
        def identity(row): return tuple(row.get(k) for k in ["name","version","source","checksum"])
        expected = {identity(row) for row in tomllib.loads(lock.decode())["package"]}
        actual = {identity(row) for row in tomllib.loads(read(guarded(probe / "Cargo.lock")).decode())["package"] if row["name"] != "native-primitive-bridge"}
        if not actual <= expected: raise ValueError("DependencyProbeDependencyIdentity")
        argv.extend(["--manifest-path", str(probe_manifest)])
        source_mode = "production_dependency_probe"
        subject["source_mode"] = source_mode
        subject["dependency_probe"] = {"root":str(probe),"source_sha256":selected["sha256"],"source_owner":owner,"scope":"Wrapper entrypoints only. Actual selected dependency method bodies, source closure, native relation and proof acceptance require separate validation."}
        guarded(work / "subject.json").write_text(json.dumps(subject, sort_keys=True)+"\n")
    results = []
    def run(label, command, limit):
        timeout = False
        try:
            def restrict():
                if label == "aeneas":
                    ceiling = config["aeneas_address_space_bytes"]
                    resource.setrlimit(resource.RLIMIT_AS, (ceiling, ceiling))
            with guarded(work / (label+".stdout.txt")).open("wb") as out_file, guarded(work / (label+".stderr.txt")).open("wb") as err_file:
                child = subprocess.run(command, cwd=source_root, env=env, stdout=out_file, stderr=err_file,
                    timeout=limit, preexec_fn=restrict, check=False)
            code = child.returncode
            out = read(work / (label+".stdout.txt"))
            err = read(work / (label+".stderr.txt"))
        except subprocess.TimeoutExpired as error:
            timeout = True
            code = None
            out = read(work / (label+".stdout.txt"))
            err = read(work / (label+".stderr.txt"))
        guarded(work / (label+".stdout.txt")).write_bytes(out)
        guarded(work / (label+".stderr.txt")).write_bytes(err)
        result = {"label":label,"argv":command,"exit_code":code,"timeout":timeout,
            "stdout_bytes":len(out),"stderr_bytes":len(err),
            "stdout_sha256":hashlib.sha256(out).hexdigest(),"stderr_sha256":hashlib.sha256(err).hexdigest()}
        results.append(result)
        print(json.dumps(result, sort_keys=True), flush=True)
        return code == 0 and not timeout
    charon_ok = run("charon", argv, config["charon_timeout_seconds"])
    aeneas_ok = False
    if charon_ok:
        if not llbc.exists(): raise ValueError("TypingTranslationMissing")
        if config.get("required_bodies"):
            raw_ir = read(llbc); ir = json.loads(raw_ir)
            if ir["has_errors"]: raise ValueError("RequiredBodyExtractionErrors")
            owner_source = read(guarded(R / owner["path"])).decode()
            rows = []
            for required in config["required_bodies"]:
                matches = []
                for function in ir["translated"]["fun_decls"]:
                    if not function: continue
                    meta = function["item_meta"]; name = meta["name"]
                    final = name[-1].get("Ident", [None])[0]
                    source_text = meta.get("source_text")
                    if (final == required["name"] and meta.get("is_local") is True
                        and isinstance(source_text,str) and required["source_marker"] in source_text):
                        matches.append(function)
                valid = len(matches)==1 and isinstance(matches[0]["body"],dict) and "Structured" in matches[0]["body"] and matches[0]["item_meta"]["source_text"] in owner_source
                rows.append({"name":required["name"],"matching_local_functions":len(matches),"complete_actual_body":valid,"functions":matches})
            closure = {"format":"core038.actual-primitive-body-closure.v1","llbc_sha256":hashlib.sha256(raw_ir).hexdigest(),"owner_sha256":hashlib.sha256(owner_source.encode()).hexdigest(),"methods":rows,"complete":all(row["complete_actual_body"] for row in rows),"proof_status":"not_checked"}
            guarded(work / "body-closure.json").write_text(json.dumps(closure,sort_keys=True)+"\n")
            if not closure["complete"]: raise ValueError("MissingActualPrimitiveBodies")
        generated = guarded(work / "generated"); generated.mkdir()
        aeneas_ok = run("aeneas", [tools["analysis"]["aeneas"]["path"],
            *config["aeneas_options"], "-dest", str(generated), str(llbc)], config["aeneas_timeout_seconds"])
    if source_bindings is not None:
        for item in source_bindings:
            if hashlib.sha256(read(guarded(source_root / item["path"]))).hexdigest() != item["sha256"]:
                raise ValueError("TypingProjectionSourceAfter")
    outcome = {"format":"core038.typing-extraction-result.v1","commands":results,
        "source_mode":source_mode,"projection_source_unchanged":True,
        "charon_succeeded":charon_ok,"aeneas_succeeded":aeneas_ok,
        "proof_status":"not_checked", "native_correspondence":"unestablished",
        "compiler_cfg_correspondence":"unestablished", "whole_product_complete":False}
    guarded(work / "result.json").write_text(json.dumps(outcome, sort_keys=True)+"\n")
    print(json.dumps(outcome, sort_keys=True))
    if not charon_ok or not aeneas_ok: raise SystemExit(1)

if __name__ == "__main__": main()
