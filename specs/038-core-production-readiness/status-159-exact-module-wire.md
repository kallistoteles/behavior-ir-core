# Retaining the exact admitted module rendering

At 256 objects, the full-transition median moved from 56.26 to 53.42 ms at eight starting steps and from 54.58 to 53.65 ms at 128 starting steps. The candidate made seven exact wire requests per measured operation and performed zero wire renders during the two large sequences, including warmups. Both releases matched the same 1,526 retained files and recovered the original response after a fresh restart. The pairs ran on isolated tmpfs.

## What changed

Each admitted module starts with an empty memo. The first call to the existing wire encoder retains its complete result for the life of that module. Later callers receive the same owned string as before. Clones made after rendering share the retained bytes. The encoder includes source metadata, so two modules with the same behavior hash may still have different retained bytes. All existing full wire comparisons use the same rendered representation. [Candidate patch](inputs/resident159/candidate.patch) · [Exact source bindings](evidence/resident159/source-binding.json)

Separate native builds match the complete wire bytes for seven admitted fixtures over all five accepted versions, 0.4 through 0.8. Each fixture includes a changed source location with the same behavior hash and a different exact rendering. Eight threads simultaneously read each cold module twice. The candidate performed one actual render for the sixteen requests. The rendered result also survives cold and warm cloning and a caller mutating its owned copy. [Native controls](evidence/resident159/controls.json)

Lean proves that each modeled call, starting from an empty or exact memo, returns the original encoder result and preserves the exact memo. It also checks that a behavior-equivalent program with changed metadata cannot use the original memo. The proof assumes the admitted program stays immutable and uses the existing encoder as a deterministic function. [Model](inputs/resident159/WireMemo.lean) · [Independent root and controls](inputs/resident159/WireMemoAudit.lean) · [Lean audit](evidence/resident159/model-audit.stdout)

## Paired diagnostic

| Starting history | Control p50/p95 (ms) | Candidate p50/p95 (ms) | Wire requests per operation | Actual renders, including warmup | Fresh recovery (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8 steps | 56.26/60.38 | 53.42/58.94 | 7 | 0 | 15.13 → 15.21 |
| 128 steps | 54.58/62.48 | 53.65/57.94 | 7 | 0 | 28.28 → 27.79 |

Both releases use the same workloads and retained original products. Each large pair uses eight warmups and 128 measured operations per arm. The instrumented candidate counts the module encoder requests and the actual renders within the timed native operation. The independent recheck verifies the original observations, response identities and fresh-process recovery without an append. [Profile](inputs/resident159/profile.json) · [Build bindings](evidence/resident159/build.json.gz) · [Raw run receipt](evidence/resident159/report.json.gz) · [Independent recheck](evidence/resident159/independent.json)

The original 128-step attempt stopped in the disk monitor when a directory scan raced with a Journal stage-file rename. The retry keeps the original binaries, test inputs, operation counts and disk ceiling. For this one missing-file condition it restarts the whole scan, with at most eight attempts. The original smoke and 8-step pairs remain as measured. [Initial receipt](evidence/resident159/report.json.gz) · [Retry profile](inputs/resident159/retry-profile.json) · [Retry receipt](evidence/resident159/retry-report.json.gz) · [Retry recheck](evidence/resident159/independent-retry.json)

## Readiness

Stage 158's separate consumer passed 143 cases. Its repository gate status is in progress. The Stage 159 source commit is prepared. The draft still points to Stage 158. [Stage 158 CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48436325249) · [Source commit](evidence/resident159/source-commit.json) · [Hosted binding](evidence/resident159/hosted-status.json)

The refreshed syntax inventory binds 180 inputs to the exact candidate, including 71 Rust sources, 19 schemas and 15 construct families. It passes the inventory omission controls. Per-construct execution and correspondence remain open. [Inventory receipt](evidence/resident159/coverage-candidate-summary.json) · [Full catalog](evidence/resident159/coverage-candidate.json.gz)

Both large medians remain above the 50 ms target on tmpfs. The prescribed ext4 qualification and whole-source correspondence remain open. The production-readiness ledger remains at **15 of 52 tasks complete**. [Readiness ledger](readiness.md)
