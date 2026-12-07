# Status 131 — recovery commit attribution and model anchor

2026-12-07 · Production-readiness assessment remains open. The 130 candidate still exceeds the frozen 50/100 ms targets at 256 objects. This checkpoint locates several parts of the remaining cost with exact output and restart comparisons. The task ledger remains at **15 complete and 37 open**.

## Model revision

Public Behavior IR main was at [8c0849fb8234](https://github.com/kallistoteles/behavior-ir/tree/8c0849fb82343ddf5a4dd99b5070ee985f8ebff0) during both head checks. All **120 benchmark model inputs** agree byte for byte with that Git tree by checked local SHA-256, Git blob identity and file size. The matched set includes 115 model-crate files, the two manifests, toolchain and Core pin, and the Safety compatibility fixture. The pinned release is Core 0.16.0 at commit 63a8c164523275e06ac1d7dc5330db4a899c9d99. This establishes that the public main version of the model inputs was already in the benchmark. [Exact model input comparison](evidence/commit131/model-inputs.json)

The pinned Safety Model documentation places ordinary lowering, execution and replay in Core. Checker 3 separately checks the installed module and complete policy set. Snapshot validation binds the original property to an exact full HistoryRef. The host enforces approved activation and excludes intervening writers, including at a migration or policy switch. A segment's evidence starts at its validated anchor. The documentation therefore supports exact history identity for the boundary and deterministic replay for reconstruction. Synchronous cryptographic prefix proof is outside these model contracts. [Safety Model reference cases](https://github.com/kallistoteles/behavior-ir/blob/8c0849fb82343ddf5a4dd99b5070ee985f8ebff0/models/examples/safety_models/README.md) · [Core 0.16 adoption](https://github.com/kallistoteles/behavior-ir/blob/8c0849fb82343ddf5a4dd99b5070ee985f8ebff0/specs/512-adopt-core-update/evidence/README.md)

## Two source-instrumented complete transitions

The isolated release build reused the exact Core and Verify libraries from 130 and recompiled Store, Engine, Models and the endpoint. Seven Store source files received timing instrumentation. The two operations used the same LegacySync workload with 256 objects and eight initial history steps. Each complete operation reproduced the eight original observations. All **22 non-timing file payloads** matched the retained original, and a fresh process recovered the exact last response without appending history. A separate trace checker reconstructed the intervals, confirmed that the five listed commit subintervals were disjoint and checked both pairs of physical file/directory sync spans. [Build and run receipt](evidence/commit131/attribute.json.gz) · [Timed trace](evidence/commit131/trace.txt) · [Independent partition](evidence/commit131/partition.json)

| Interval, ms | Finish | Activate |
| --- | ---: | ---: |
| Complete operation | 142.45 | 130.88 |
| Commit including recovery support | 95.13 | 99.92 |
| Recovery provenance | 24.95 | 19.67 |
| Publish recovery support | 11.93 | 13.37 |
| Rederive Store decision | 3.82 | 10.16 |
| Publish history event | 11.55 | 11.89 |
| Session acceptance | 2.31 | 1.00 |
| Remaining commit time after the preceding five intervals | 40.58 | 43.83 |

The file and directory syncs contributed 16.03 and 15.02 ms within the two publication spans combined. Those values exclude reply delivery. The retained replay inside provenance took 22.34 and 13.58 ms. Two event-hash calls per operation consumed 14.93 and 13.16 ms inclusive. Inclusive counters illustrate particular calls and can overlap other rows.

The five candidate calls consumed 11.34 and 11.09 ms inclusive. The nested memo/normalization path consumed 0.86 and 0.92 ms. The remainder, **10.47 and 10.17 ms**, is in the caller, which validates the candidate basis and constructs full JSON content before using the memo. Optimizing the memo would leave this measured work in place. The next comparison can test borrowing the exact candidate inputs before construction, with the original constructor as fallback. It must preserve history/store/frame checks, malformed-input diagnostics, complete candidate identity and attachment of authorization evidence. The larger provenance interval needs its own exact reconstruction check before any work can be removed.

Timing probes and trace writes can alter scheduling. These are elapsed-time observations from two instrumented transitions. They do not update the four-cell quantiles, certify any source theorem or qualify the deployment. The parent production subject remains Native954. The full P1–P8, latency and independent release acceptance obligations remain open. [Timing instrumentation](inputs/commit131/trace_store131.py) · [Independent checker](inputs/commit131/check_trace131.py)
