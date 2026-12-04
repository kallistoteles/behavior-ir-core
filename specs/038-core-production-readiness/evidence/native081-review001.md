# Native081 review: separate axes

Scope: `inputs/admission_native081.py`, `admission_native_probe081.rs`, `test_admission_native081.py` and the prospective native-conformance plan, against research parent03fd11e. Reviewers use fresh contexts, read-only exact files and retained controls; neither runs builds/tests or changes sources. Production source is outside the change.

## Standards

Reviewer `/root/native081_standards` reports a hard Constitution III issue: the original missing-import red/four green controls cover `compare` and `dependency_artifacts`, not the Rust probe or all deterministic orchestration/file/source behavior. This is retained as a qualification gap. Additional controls cover source/subject/corpus/tool/file-bound/artifact-path checks, but do not retroactively establish the missing history. No constitutional waiver, product acceptance or merge approval is claimed.

The reviewer also identifies evidence ordering through Cargo insertion order as a Constitution IV concern. Dependency names are now sorted before evidence construction. A long `main` handling setup/build/mutation/comparison is a possible divergent-change smell, not a separately documented prohibition.

## Spec

Reviewer `/root/native081_spec` reports two P2 issues: execution originally checks only the corpus row count, and trusts staged candidate-subject rows without binding their bytes to the root subject. New tests are observed failing on three missing helpers before implementation. The implemented guards check full corpus count/order/path/UTF-8 length/hash and bind the complete prepared plan/corpus/subject in monitored F configuration. Staged/root subject bytes and the pinned digest must match before use. Checks repeat after execution.

The reviewer independently confirms both findings resolved in the tested snapshots: corpus omission/reordering/duplication/same-size text replacement and subject substitution/wrong digests are discriminated. The follow-up records seven green tests and exact current/tested source agreement. An eighth subsequent control admits only Cargo's exact top-level `libbehavior_core.rlib` exception and rejects unrelated paths. No source/proof/product overclaim or scope creep is found. Cargo selection is bound by the reviewed outer QA17 runner and its captured pinned environment, rather than an arbitrary inherited Cargo executable.

## Disposition

Spec: two findings resolved. Standards: deterministic evidence ordering fixed; incomplete test-first/unit qualification remains. The completed202-fixture native run is diagnostic finite evidence. It does not close a task, constitute mathematical source correspondence, validate all resource/depth behavior, or grant production/release authority. Complete failed runs001/002 and successful003 are retained separately in `admission-feasibility-081.json`.
