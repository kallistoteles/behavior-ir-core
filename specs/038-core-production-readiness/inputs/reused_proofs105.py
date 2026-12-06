"""Exact owned derivation of the v2 orchestration: reuse a validated generic tool.

No proof/kernel checks are removed. Original source stays immutable. The only
semantic change in this orchestration is eliminating repeated tool compilation;
all source/type/axiom/export/fresh-kernel and wrong-proof checks stay intact.
"""
import json,subprocess
from pathlib import Path
from check_proofs import (_validate_roots,NAME,declared_environment_v2,digest,
    write_once,theorem_audit_source_v2,validate_theorem_audit_v2)

def check_declared_proof_reused105(
    *,
    project,
    compiled,
    sdk,
    backend,
    env,
    modules,
    roots,
    expected_files,
    out,
    kernel_mode="all-imports",
    imported_context=None,
    replay_tool=None,
    generated_checkpoint=None,
):
    """Compile exact selected sources and audit types/axioms, then fresh kernel.

    The caller binds extraction/cfg/tool provenance before entering this engine.
    This result certifies only the supplied theorem subjects; native B01–B10
    aggregation additionally needs the complete independently declared closure.
    No supplied runner, report flag, or cached .olean can establish success.
    """
    _validate_roots(roots)
    if kernel_mode not in {"all-imports", "selected-root-export-v1", "selected-root-literal-replay-v2"}:
        raise ValueError("DeclaredProofKernelMode")
    project, compiled, sdk, backend, out = map(
        Path, (project, compiled, sdk, backend, out)
    )
    if (
        not isinstance(modules, list)
        or not modules
        or len(modules) != len(set(modules))
        or any(NAME.fullmatch(name) is None for name in modules)
        or set(expected_files) != set(modules)
        or list(compiled.iterdir())
    ):
        raise ValueError("DeclaredProofFreshProject")
    prefix, verify_imports = declared_environment_v2(
        compiled=compiled,
        sdk=sdk,
        backend=backend,
        env=env,
        modules=modules,
        imported_context=imported_context,
    )
    paths = {name: project / (name.replace(".", "/") + ".lean") for name in modules}

    def verify_sources():
        verify_imports()
        for name, path in paths.items():
            if path.is_symlink() or digest(path) != expected_files[name]:
                raise ValueError("DeclaredProofSourceChanged")

    verify_sources()
    audit = project / "Audit.lean"
    write_once(audit, theorem_audit_source_v2(modules[-1], roots).encode())
    audit_digest = digest(audit)
    out.mkdir(parents=True, exist_ok=False)
    commands = []

    def run(label, argv, seconds=300, expected_exit=0, command_env=None):
        if generated_checkpoint is None:
            raise ValueError("MissingGeneratedCheckpoint105")
        generated_checkpoint("before", label)
        log = out / label
        log.mkdir()
        with (
            (log / "stdout.txt").open("xb") as stdout,
            (log / "stderr.txt").open("xb") as stderr,
        ):
            child = subprocess.run(
                argv,
                cwd=backend,
                env=env if command_env is None else command_env,
                stdout=stdout,
                stderr=stderr,
                timeout=seconds,
                check=False,
            )
        row = dict(
            label=label,
            argv=argv,
            exit_code=child.returncode,
            stdout_sha256=digest(log / "stdout.txt"),
            stderr_sha256=digest(log / "stderr.txt"),
        )
        commands.append(row)
        if expected_exit:
            row["expected_exit_code"] = expected_exit
        write_once(log / "result.json", row)
        generated_checkpoint("after", label)
        if child.returncode != expected_exit:
            raise ValueError("DeclaredProofCommand:" + label)
        return log

    # Same literal-replay source and default kernel, with a completed generic
    # build reused rather than linking a new119MB binary for every proof.
    if kernel_mode != "selected-root-literal-replay-v2":
        raise ValueError("ReusedReplayMode")
    from kernel_literal_replay_v2 import SOURCE
    from replay_tool091 import validate
    qualified = validate(replay_tool, sdk)
    replay = project / "KernelLiteralReplay.lean"
    write_once(replay, SOURCE.encode())
    replay_digest = digest(replay)
    c_source = Path(qualified["c_source"]["path"])
    binary = Path(qualified["binary"]["path"])
    c_digest = qualified["c_source"]["sha256"]
    binary_digest = qualified["binary"]["sha256"]
    cc = qualified["compiler"]

    for name in [*modules, "Audit"]:
        destination = compiled / (name.replace(".", "/") + ".olean")
        destination.parent.mkdir(parents=True, exist_ok=True)
        log = run(
            "lean-" + name.replace(".", "-"),
            [
                *prefix,
                str(sdk / "bin/lean"),
                "-j1",
                "-s131072",
                "-M4096",
                "-R",
                str(project),
                "-o",
                str(destination),
                str(project / (name.replace(".", "/") + ".lean")),
            ],
        )
    rows = [
        json.loads(line.removeprefix("CORE036_PROOF_AUDIT "))
        for line in (log / "stdout.txt").read_text().splitlines()
        if line.startswith("CORE036_PROOF_AUDIT ")
    ]
    if len(rows) != 1:
        raise ValueError("DeclaredProofAuditOutput")
    validate_theorem_audit_v2(rows[0], roots)
    export_policy = None
    literal_replay_control = None
    if kernel_mode in {"selected-root-export-v1", "selected-root-literal-replay-v2"}:
        from kernel_export_v2 import validate_export

        export_log = run(
            "export-roots",
            [
                *prefix,
                str(sdk / "bin/leanexport"),
                modules[-1],
                "--",
                *[r["declaration"] for r in roots],
            ],
        )
        export_file = export_log / "stdout.txt"
        export_digest = digest(export_file)
        export_policy = validate_export(export_file.read_bytes(), roots)
        if kernel_mode == "selected-root-export-v1":
            run("fresh-kernel", [*prefix, str(sdk / "bin/leanchecker"), "--from-export", str(export_file)], seconds=1800)
        else:
            from kernel_literal_replay_v2 import wrong_root_proof

            if digest(replay) != replay_digest or digest(binary) != binary_digest or digest(c_source) != c_digest:
                raise ValueError("LiteralReplayPreparedToolChanged")
            argv = [str(binary)]
            positive = run("fresh-kernel", [*argv, str(export_file)], seconds=1800)
            if "Core036 fresh default kernel accepts the solution" not in (positive / "stdout.txt").read_text():
                raise ValueError("LiteralReplayMissingAcceptance")
            mutant = out / "wrong-root-proof.jsonl"
            write_once(mutant, wrong_root_proof(export_file.read_bytes(), export_policy, roots))
            mutant_digest = digest(mutant)
            validate_export(mutant.read_bytes(), roots)
            rejected = run("fresh-kernel-wrong-proof", [*argv, str(mutant)], seconds=1800, expected_exit=1)
            rejection = (rejected / "stdout.txt").read_text()
            if "Core036 fresh default kernel rejects the solution" not in rejection or "mismatch" not in rejection:
                raise ValueError("LiteralReplayWrongProofNotRejectedByKernel")
            if digest(replay) != replay_digest:
                raise ValueError("LiteralReplaySourceChanged")
            if digest(mutant) != mutant_digest:
                raise ValueError("LiteralReplayMutantChanged")
            if digest(binary) != binary_digest or digest(c_source) != c_digest or digest(cc["path"]) != cc["sha256"]:
                raise ValueError("LiteralReplayCompiledToolChanged")
            literal_replay_control = dict(
                source_sha256=replay_digest,
                c_source_sha256=c_digest,
                executable_sha256=binary_digest,
                compiler=cc,
                wrong_proof_sha256=mutant_digest,
                rejection_exit_code=1,
                scope="same default kernel, explicit literal prerequisite scheduling, unchanged quotient/constructor/recursor checks",
            )
        if digest(export_file) != export_digest:
            raise ValueError("DeclaredProofExportChanged")
    else:
        run(
            "fresh-kernel",
            [*prefix, str(sdk / "bin/leanchecker"), "--fresh", modules[-1]],
            seconds=1800,
        )
    verify_sources()
    if digest(audit) != audit_digest:
        raise ValueError("DeclaredProofAuditChanged")
    result = dict(
        format="core036.declared-proof-check.v2",
        status="proved_for_declared_subject",
        expected_roots=roots,
        audit=rows[0],
        commands=commands,
        source_sha256=expected_files,
        audit_sha256=audit_digest,
        feature_native_status="unestablished",
        feature_complete=False,
    )
    if export_policy is not None:
        result.update(
            kernel_scope="selected_expected_root_transitive_dependencies",
            all_imported_constants_rechecked=False,
            export_sha256=export_digest,
            export_policy=export_policy,
            literal_prerequisites_explicitly_scheduled=kernel_mode == "selected-root-literal-replay-v2",
        )
    if literal_replay_control is not None:
        result["literal_replay_control"] = literal_replay_control
    validate(replay_tool, sdk)
    result["reused_replay_tool"] = qualified
    write_once(out / "result.json", result)
    return result
