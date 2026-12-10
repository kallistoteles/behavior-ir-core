# Stage 163 · Reuse of decoded recovery facts

The candidate removes one duplicate facts decode from current invocation replay. The existing invocation decoder produces the typed facts and retains an immutable borrow of their source. The existing decision validator can reuse that successful decode when it receives the very same source value. For a different value or the fallback text codec, it runs the original decoder. Closed record checks, the diagnostic order, the choice of execution profile, the full outcome comparison and commit authority all pass through their existing checks.

The source branch is based on the file-backed Stage 160 native tree. The candidate changes two Core files. Its separate branch preserves the WAL draft as an independent experiment. [Candidate source](https://github.com/kallistoteles/behavior-ir-core/commit/33203e8f0ba84f997bc9e466e7622867d5bdca3b)

## Exact comparison

Each row covers 256 objects and 32 measured Session operations after eight warmups. The tmpfs pairs run in opposite order at the two history lengths. The control for the ext4 row is the earlier Stage 162 file-backed pass on the same host and workload. The ext4 runs were sequential across stages and show different physical sync costs. The phase column is the median of the existing recovery-provenance check span.

| Filesystem and starting history | Control p50/p95 ms | Candidate p50/p95 ms | Recovery verification median ms |
| --- | ---: | ---: | ---: |
| tmpfs, 8 | 41.78 / 43.84 | 42.13 / 46.63 | 6.10 → 5.62 |
| tmpfs, 128 | 42.11 / 44.44 | 42.22 / 43.08 | 6.38 → 5.64 |
| ext4, 8 | 69.04 / 93.13 | 76.60 / 111.53 | 6.98 → 6.32 |

The ext4 candidate and each tmpfs arm matched the archived canonical documents and all eight original observation products through operation 40. The two tmpfs cells compared 210 and 330 retained files per arm. Every candidate operation reused one checked decode. Each fresh process reestablished the expected history and delivered the original response without appending an event.

## Correspondence and controls

The source guard compares the immutable borrow returned by the first decoder with the value going into the current validator. The decoder is a deterministic function of that immutable value. When the guard matches, a second decode of that value succeeds with the same typed facts. Its result here serves only as a check, so the existing prefix and suffix of the validator determine exactly the same outcome. The text fallback obtains its own decoded value and runs the facts check.

The Lean model checks this law over arbitrary deterministic decoders and the existing error order. Its separate import rechecks the theorem and the changed-source, earlier-error and later-error controls without axioms. The model establishes the reuse law under the source identity premise. The native controls check that premise and all 14 selected tests pass, including the archived command record, the retained invocation and the existing typed replay errors. [Lean model](evidence/resident163/RecordedFacts.lean) · [Native checks](evidence/resident163/native-tests.json)

## Decision

Reuse saves roughly 0.5–0.7 ms in the isolated recovery-verification phase on tmpfs. The paired full-transition medians remain around 42 ms and show no repeatable end-to-end benefit. The complete ext4 candidate remains above the 50 ms p50 and 100 ms p95 targets. Its observed file and directory sync spans reached a 21.53 ms median, compared with 13.33 ms for the earlier control.

Keep the candidate as research evidence. The 52-task production ledger remains at 15 complete. Release-wide correspondence, physical lifecycle and the canonical release qualification still require evidence. [Complete run archive](evidence/resident163/evidence.tar.gz)
