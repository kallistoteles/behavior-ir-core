# Status 150 — clean Core candidate passes hosted native qualification

2026-12-09 · The clean composed Core candidate passed both jobs in the unchanged GitHub Core CI workflow. The run used commit `1cdf9fab7eca2e875fbcd97a9a14f1e48109ebe1` and checkout tree `e6f419239ac9bcafd0fe2f4bb105157b8f82592d`. Both jobs checked out the verified draft PR merge commit. The tree contains the 1,682 verified source, support and fixture files, with 13 source changes against the CI baseline. [Draft PR 41](https://github.com/kallistoteles/behavior-ir-core/pull/41) · [Clean hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48398532046) · [Exact source patch](inputs/endpoint149/composed149-clean.patch)

## Hosted results

| Scope | Diagnostic revision | Clean revision |
| --- | --- | --- |
| Repository gate script | 2,000 passed, 0 failed, 34 ignored across 259 Cargo summaries | 2,000 passed, 0 failed, 34 ignored across 259 Cargo summaries |
| External consumer | 143 passed, 0 failed, 0 ignored across 31 Cargo summaries | 143 passed, 0 failed, 0 ignored across 31 Cargo summaries |

The gate counts are occurrences in Cargo summaries across the workspace, work-accounting and nested gate invocations. The two jobs also include formatting, Clippy, workspace build, determinism, boundary, public-surface, workflow, terminology and script checks as configured by the repository. The diagnostic run exercised the previously failing admitted builder path through construction, publication, intentional bad-support handling and reopen. Only the diagnostic lines in the pre-existing integration test were removed for the clean revision. [Status 149 diagnosis](status-149-hosted-native-qualification.md) · [Diagnostic hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48393754365) · [Job and checkout receipts](evidence/endpoint150/hosted-native.json)

The pinned source comparison confirms the original operand visitation order, operator checks, diagnostic order and construction code within the type-checker frame split. Reversing operand traversal and changing `Not` arity each make that comparison fail. The argument covers this transformation when the relevant existing functions return. Whole-source P1–P8 remain open. [Source argument](inputs/endpoint150/typecheck-frame-argument.md) · [Comparison receipt](evidence/endpoint150/typecheck-frame.json)

## Coverage and the next staged performance change

The updated source inventory covers 71 Rust files, 19 schemas, all 15 tracked language and interface families, formats 0.4–0.8 and the eight required observations. It updates 14 source identities. Its original omission controls pass. The archive is bound to the clean CI source and records declarations and existing evidence links. Complete dynamic compatibility and mathematical coverage still need to be established. [Source inventory summary](evidence/endpoint150/coverage-candidate-summary.json) · [Exact compressed inventory](evidence/endpoint150/coverage-candidate.json.xz)

A separate staged Store change avoids hashing the archived action bundle a second time during local event construction. It binds the successfully hashed bundle directly to the new event and proceeds through the same kind, parent and position checks. The ordinary hashing of imported events retains the original bundle validation. The extracted control-flow comparison matched 576 old/new outcomes with test dependencies for hashing, serialization and migration, including 558 errors. It rejected controls that skipped kind validation or repeated the bundle check. The patch also extends the existing Journal test with comparisons against the ordinary event hash and complete canonical bytes. This staged change still needs Core crate tests and timing. [Exact staged patch](inputs/endpoint150/action-bundle-hash.patch) · [Control-flow evidence](evidence/endpoint150/action-bundle-hash-flow.json) · [Verified staged Git tree](evidence/endpoint150/action-bundle-git.json)

## Production readiness

The hosted run qualifies native quality and external compatibility for the exact clean source on Ubuntu 24.04. Canonical release qualification, independent owned reproduction, P1–P8 and complete coverage and storage/lifecycle qualification remain open. The latest frozen ext4 diagnostic at 256 objects still measures p50/p95 of 127.79/179.73 ms and 99.79/126.62 ms. The acceptance targets are 50/100 ms. The isolated staged bundle change has no measured savings. Production remains on Native954, with 15 of 52 readiness tasks complete. [Frozen matrix](status-145-frozen-ext4-diagnostic.md) · [Readiness ledger](readiness.md)
