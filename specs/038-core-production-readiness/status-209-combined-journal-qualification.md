# Stage 209 — Combined Journal qualification

All 13 repository quality stages passed on the exact combined runtime tree b760632c3e5698fda7a040a9da3500a9777db7dd. The local composition includes the closed-decoder fix from PR 47 and the file-type fix from PR 48. Both Cargo graphs resolved in locked offline mode. The full gate run used the pinned Rust toolchain, development and test optimization level 1, offline Cargo and the exact tracked source. [Validation receipt](evidence/combined-qualification209/audit.json) · [Raw logs and build profile](evidence/combined-qualification209/archive-index.json)

The initial attempt reached the last gate and stopped when a script test could not find `rg`. The complete retry used the existing Nix store ripgrep with the same source, lockfiles, scripts and execution limits. The archive includes both runs.

| Check | Result |
| --- | ---: |
| Workspace tests | 1,794 passed |
| Prepared and incremental validation instrumentation | 70 passed |
| External consumer | 143 passed |
| All Rust test pass occurrences | 2,007 |
| Existing ignored occurrences | 34 |
| Scoped Lean roots rechecked | 10 |
| Scoped negative proof controls reproduced | 2 |

The source comparison binds the typed writer, decoded entry, regular-file reader, and file and directory ordering to their respective Stage 204 and 205 proof subjects. The two fresh Lean replays reproduce their expected types and proof controls. The transport inherits the disclosed native representation and filesystem premises, which still require complete P5 and deployment validation. [Typed writer](status-204-journal-typed-roundtrip.md) · [File-type reader](status-205-journal-file-classification.md)

Stage 208 uses the same combined tree and records 5 complete resident cohorts within the revised p95 limit of 65 ms. The full local gate supplements that result. Release artifact reproduction, qualification of the intended device and the remaining whole-source correctness and lifecycle requirements are open. [Latency reassessment](status-208-resident-latency-target.md) · [Production-readiness ledger](readiness.md)
