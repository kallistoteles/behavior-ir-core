# Status 153 — exact Journal encoding and same-state history

2026-12-09 · The staged Journal change reuses the event bytes already generated for hashing. The isolated comparisons saved about **1.5 ms** across hash and publication encoding. A separate lifecycle case validates a program change and two events that keep the same state identity. The earlier invocation-encoding revision passed both hosted jobs, recording 2,000 passing gate results, 34 ignored entries and no failures, plus all 143 external consumer tests. [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48411584364) · [Final job receipt](evidence/endpoint153/hosted-invocation.json)

## Reuse the hash input under the existing Journal contract

Store produces the canonical bytes and digest for the same immutable action event. The staged code retains the bytes for Journal when the event qualifies for the original strict codec at **one level below the document root**. Journal renders the envelope with the same field order and substitutes those bytes in the record field. Deeper values and ordinary publications keep the existing encoder and reader check. The new path uses the same locked product checks, size and destination checks, staged writes, rename and sync sequence. A source comparison checks that the physical writer body matches after substituting its reader-compatibility callback. [Exact staged patch](inputs/endpoint153/journal-encoding.patch) · [Source and proof checks](evidence/endpoint153/journal-encoding-proof.json)

| Retained Journal entry | Old hash and Journal encoding | Staged hash and Journal encoding | Old Journal encoding | Staged Journal encoding |
| --- | ---: | ---: | ---: | ---: |
| Finish, 120,750 bytes | 3.886 ms | 2.390 ms | 1.706 ms | 0.149 ms |
| Activate, 121,157 bytes | 3.899 ms | 2.397 ms | 1.710 ms | 0.148 ms |

The comparison compiles the extracted staged methods and uses the pinned libraries for the ordinary path. It matches 78 cases, including exact event identities and bytes for both retained entries, and rejects controls with the wrong hash domain, quoted record text, or bypassed depth eligibility. The timings are medians of 101 alternating pairs per entry. The combined column sums the two intervals within each iteration. The measurements exclude storage locks and device I/O. [Journal encoding probe](evidence/endpoint153/journal-encoding-probe.json)

The fresh Lean check proves reader eligibility for an enclosing document when its placeholder frame passes and its embedded event fits one level down. A second theorem shows why eligibility at the event root alone is insufficient. The Rust check connects the modeled depth charge to the staged guard. The retained byte buffer lasts through the local action commit. This does not close whole-source P5 or P6. [Lean model](inputs/endpoint153/JournalEncoding.lean) · [Staged Git tree](evidence/endpoint153/journal-encoding-git.json)

## Same state, different history and program

The lifecycle probe starts with the frozen 256-object program and eight historical steps. It then admits a compatible program with a command-only action. Establishment fails with `SESSION_PREFIX_INVALID` when the old program is missing. With both exact programs, establishment succeeds. Two command-only commits advance the history from position 8 to 10 and preserve the original state identity. The old pending action is refused with `SESSION_HISTORY_MOVED` even though its state identity still matches.

Each accepted transition matches all eight observations of an independent ordinary run. Each produces two equal command intents, with distinct occurrence identities across the four committed occurrences. A separate byte audit rebuilds the two event identities and the entire command stream from the persisted documents and matches the observed digest. A fresh process delivers the original response without appending and rejects recovery of the stale action with `SESSION_OPERATION_CONFLICT`. [Lifecycle harness](inputs/endpoint153/same_state.rs) · [Native lifecycle receipt](evidence/endpoint153/same-state-probe.json) · [Independent byte audit](evidence/endpoint153/same-state-audit.json)

The lifecycle probe uses the retained Stage 145 libraries on isolated tmpfs. With the full archive, the changed-program establishment took 1.46 seconds in this run. The two prepares took 21.7 and 22.2 ms, and the two commits took 33.3 and 33.9 ms. These are individual scoped observations. The frozen ext4 qualification and the full release criteria remain open.

## Readiness

The readiness ledger remains at **15 of 52 tasks complete**. Whole-source P1–P8, complete compatibility and lifecycle coverage, device qualification and independent release reproduction remain open. The staged Journal change has no measured end-to-end speedup. [Readiness ledger](readiness.md)
