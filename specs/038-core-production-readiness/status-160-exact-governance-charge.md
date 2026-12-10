# Reusing governance encoding and validation inputs

At 256 objects, the full-transition median moved from 52.09 to 48.75 ms at eight starting steps and from 51.10 to 47.42 ms at 128 starting steps. The candidate used the exact hash input length for 272 of 272 budget checks across the two large sequences, including warmups. Both releases matched the same 1,526 retained files and recovered the original response after restart. The workloads ran on isolated tmpfs.

## What changed

The candidate uses the exact byte count already produced by the content hash operation. For a strict shallow claim, replacing the encoded null placeholder with the encoded content gives the complete claim length. Store still charges both the content and the claim against the same 1 MiB memo limit. The strict-codec fallback or absence of an exact count still takes the existing streaming budget check. The memo still compares the complete original input on a hit. [Candidate patch](inputs/resident160/candidate.patch) · [Exact source bindings](evidence/resident160/source-binding.json)

Governance validation now passes a borrowed decision to Core. Both the owned and borrowed paths call the same typed decision validator. The borrowed path retains the strict codec fallback and its errors. Live evaluation, policy authorization and commitment still run under the existing checks. [Native controls](evidence/resident160/controls.json)

Each release ran 100 governance cases and 312 decision cases based on four retained claims. The controls compare identities, full-claim hashes, encoded charges and exact errors. The production budget predicate admitted 1,048,574 and 1,048,576 bytes and refused 1,048,578. Tests also cover UTF-8 and escapes, deep accepted and rejected claims, malformed hash fields, and successful and rejected 0.7 and 0.8 decisions. Lean checks the length substitution and the borrowed validator's result and error projection under their stated premises. [Model](inputs/resident160/ExactCharge.lean) · [Audit roots and controls](inputs/resident160/ExactChargeAudit.lean) · [Lean audit](evidence/resident160/model-audit.stdout)

## Paired diagnostic

| Starting history | Control p50/p95 (ms) | Candidate p50/p95 (ms) | Candidate work p50 (ms) | Budget check p50 (µs) |
| --- | ---: | ---: | ---: | ---: |
| 8 steps | 52.09/57.45 | 48.75/56.09 | 6.45 → 4.99 | 689.8 → 0.2 |
| 128 steps | 51.10/56.92 | 47.42/54.35 | 6.32 → 4.88 | 687.0 → 0.2 |

Both releases use the same workloads and retained original products. Each large pair uses eight warmups and 128 measured operations per arm. The instrumented candidate counts the production size-reuse branch and the earlier wire memo calls. The independent recheck verifies the original observations, response identities and fresh-process recovery without an append. [Profile](inputs/resident160/profile.json) · [Build bindings](evidence/resident160/build.json.gz) · [Raw run receipt](evidence/resident160/report.json.gz) · [Independent recheck](evidence/resident160/independent.json)

## Two transitions on the data volume

The same Stage 160 binary matched all 22 smoke files on the local ext4 data volume. A fresh process recovered the original response without an append. These two sequential observations start from eight history steps at 256 objects. They leave the ext4 latency distribution unmeasured.

| Action | Complete on tmpfs (ms) | Complete on ext4 (ms) | Ext4 commit with recovery (ms) | Ext4 Journal sync spans (ms) |
| --- | ---: | ---: | ---: | ---: |
| finish | 42.48 | 73.39 | 54.33 | 23.65 |
| activate | 38.88 | 104.74 | 78.04 | 50.69 |

Preparation took about 14 ms on both filesystems. Most of the extra time was in commit and delivery. The trace includes two Journal file syncs and two Journal directory syncs in each ext4 transition. [Ext4 profile](inputs/resident160/ext4-profile.json) · [Ext4 receipt](evidence/resident160/ext4-smoke.json) · [Raw samples](evidence/resident160/ext4-result.json) · [Trace](evidence/resident160/ext4-resident-trace.json)

## Readiness

Stage 158 passed all 13 repository checks and the separate consumer job. Stage 159 passed the same repository and consumer gates. The Stage 160 source is on draft PR #41. [Stage 158 CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48436325249) · [Stage 159 CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48441260389) · [Stage 160 CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48445042434) · [Source commit](evidence/resident160/source-commit.json) · [Hosted binding](evidence/resident160/hosted-status.json)

The refreshed syntax inventory binds 180 inputs to the exact candidate, including 71 Rust sources, 19 schemas and 15 construct families. It passes the inventory omission controls. Per-construct execution and correspondence remain open. [Inventory receipt](evidence/resident160/coverage-candidate-summary.json) · [Full catalog](evidence/resident160/coverage-candidate.json.gz)

Both large tmpfs workloads met the 50 ms median target. The prescribed ext4 qualification and whole-source correspondence remain open. The production-readiness ledger remains at **15 of 52 tasks complete**. [Readiness ledger](readiness.md)
