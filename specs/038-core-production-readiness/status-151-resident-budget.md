# Status 151 — resident latency budget and action evidence projection

2026-12-09 · The archived 256-object endpoint misses the latency target even when the arithmetic removes all preparation time. A staged change removes a redundant evidence projection and saves **0.33–0.38 ms** in isolation on the two retained inputs from that workload. The separate action bundle hash candidate passed both hosted jobs, with 2,000 passing gate results, 34 ignored entries and no failures, plus all 143 external consumer tests. [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48402871119) · [Job receipt](evidence/endpoint151/hosted-action-bundle.json) [Frozen diagnostic](status-145-frozen-ext4-diagnostic.md) · [Archived budget recomputation](evidence/endpoint151/resident-budget.json)

## The 50 ms budget

| 256-object workload | Observed p50 / p95 | After subtracting all preparation | Commit cap for 50 ms p50 if preparation is capped at 20 ms | Commit cap for 50 ms p50 if preparation is capped at 10 ms |
| --- | ---: | ---: | ---: | ---: |
| 8 prior steps | 127.79 / 179.73 ms | 96.90 / 153.07 ms | 17.13 ms | 27.13 ms |
| 128 prior steps | 99.79 / 126.62 ms | 72.26 / 94.18 ms | 22.48 ms | 32.48 ms |

The caps come from the nearest-rank percentiles after capping the individual measured samples and holding decode, delivery and the rest of the samples fixed. They specify combinations of phase reductions that would have fitted the observed samples. The checker returns a failing exit status for the original samples and verifies all prescribed inputs and archived sample hashes. Stage 146 measured about 14 ms of support and event file and directory synchronization inside two commits. That isolated measurement leaves little room for commit computation under a 17 ms cap. [Budget checker](inputs/endpoint151/resident_budget.py) · [Commit attribution](status-146-commit-attribution.md)

At 256 objects, establishment measured 1.66 seconds with 8 prior steps and 22.05 seconds with 128 prior steps. The first 128 contiguous operations took 17.21 and 12.89 seconds respectively, including the original warmups, ahead of the separate observation audits. The recomputation verifies the original contiguous 1, 8, 32 and 128 operation totals and reports establishment separately. The original measurements do not identify the cause of the variation in resident timing. [Contiguous samples](evidence/endpoint151/resident-budget.json)

## Checked evidence without a second representation

The action candidate checks closed field shapes, canonical ordering, unique identities and the hash of query members in Verify. It previously serialized those already checked values into a second JSON object, built Core `Facts` and discarded them. The staged code retains the full Verify check. The original Core projection stays as the reference used by the producer tests. A source argument maps each verified field and uniqueness check to the relevant branch of the pinned Core parser. [Projection argument](inputs/endpoint151/evidence-projection-argument.md) · [Staged source patch](inputs/endpoint151/evidence-projection.patch)

| Input to the isolated validator | Old median | Staged median |
| --- | ---: | ---: |
| Retained finish, 14,234 bytes | 0.833 ms | 0.449 ms |
| Retained activate, 14,187 bytes | 0.805 ms | 0.472 ms |

The probe compiles the original and staged validation code against the pinned Core library. It matched 289 results or exact errors, including 39 independent producer cases. The controls that skipped identity ordering and query digest validation failed the comparison. The measurements used 101 alternating pairs for each retained transition. The probe does not exercise the complete invocation, journal, or endpoint. Native qualification of this staged code remains to be run. [Source probe and timings](evidence/endpoint151/bundle-projection-probe.json)

Each retained support document also contains two byte-equivalent instances of the complete decision, one in the bundle and one inside the response. The duplicated canonical decision lengths are 103,448 and 103,751 bytes. That byte count gives a separate, concrete target for sharing the preparation and encoding of observations. The byte audit makes no new timing claim about duplicate encoding. [Retained support bytes](evidence/endpoint151/support-bytes.json)

## Readiness

The readiness ledger remains at **15 of 52 tasks complete**. Whole-source P1–P8, full compatibility and lifecycle coverage, frozen latency acceptance, physical deployment qualification and independent release reproduction remain open. [Readiness ledger](readiness.md)
