# Checkpoint036 — one owner for checked physical publication

**Result: one complete product check replaces two, with exact observed behavior; no endpoint latency gain is demonstrated.** The full production goal remains active with 10 of 37 task checkboxes complete.

Journal previously validated the complete immutable commit product, published it, then called Memory's commit, which repeated the same guard under the same cache mutex and writer lock. A private `commit_with_publication` now owns the sequence: original complete guard, successful publication callback, unchanged infallible cache application. HeadMoved and guard errors never call publication; publication errors never apply provisional cache data. The exclusive borrow spans all three phases. Public Backend, serializers, disk formats, identities, trust and finality are unchanged.

The original production guard (2,700 bytes), guard branch (294 bytes) and application (570 bytes) are preserved exactly, excluding the test-only counter. [Source-body evidence](evidence/publication-check-body-001.json) establishes that narrow source fact, not complete native/library/compiler/IO adequacy or P5. One private owner is useful independently of performance; no reusable token or additional cache is introduced.

## Performed validation

The genuine work-counter red observes two complete checks for a successful legacy Journal publication. Final tests require exactly one in both history formats and compare complete record/head/results with a separate Memory reference. Callback ordering controls cover moved parent, invalid product, publication failure and success, including complete cache preservation on errors.

All seven Journal unit cases pass, including 64 actual process exits and four operational-error subprocesses. A further 142 tests pass across nine integration targets, and all-target/all-feature Store Clippy passes. These are native tests under stated filesystem/device premises, not device power-loss certification. Separate fresh-context Standards and Spec reviews report no findings; [their scope is recorded](evidence/publication-check-review-001.md).

[Canonical031](evidence/current-native-quality-013.json) passes all 13 unchanged stages: 1,981 Rust pass occurrences, zero failures, 34 preexisting ignores, 255 result groups and 42 Python checks. Its 1,627 native source inputs are rechecked after normal completion and complete process closure, without killed leftovers. Wall time is 1,610.258 seconds. Canonical030 remains historical evidence for checkpoint035.

## Complete diagnostic endpoint

The [prospectively frozen pilot](inputs/publication-check-pilot.json) compares fresh original and candidate binaries at 256 objects/history 8, with 8 warmups and 128 measured operations each. The binaries differ. All 420 non-timing original files are byte-identical; independent cold recovery returns the exact original response without appending an event.

| Diagnostic cohort | p50 | p95 |
|---|---:|---:|
| Fresh original | 206.636 ms | 230.584 ms |
| One checked publication | 229.500 ms | 258.885 ms |

The candidate quantiles are higher. Separately timed cohorts establish neither a causal regression nor a general product SLO. The conclusion is **work reduced, latency gain not demonstrated**. The 100 ms target remains unmet, and full original-eight/Safety-inclusive costs and the complete lifecycle/matrix remain required. [Comparison and component medians](evidence/publication-check-cost-001.json) retain the actual outcome; component medians are not additive. Older cohorts are not substituted for this fresh baseline.

## Retention and remaining work

[Complete source retention](evidence/publication-check-sources-001/index.json) covers all 24 new run input tables. The new standard archive maps 905 files to 462 verified payloads, including both complete projects, binaries, originals, timings and before/after source versions. The work red, missing-API compile red and allocation-selector red retain their distinct outcomes.

Phase19 preserves the original cumulative clock and extends its declared engineering budget by 7,200 seconds; six discriminating controls pass. Evidence128 keeps all other resource conditions unchanged. Qualified cleanup frees 77,028,663 apparent bytes from a closed historical measurement copy only after checking every file against its existing archive; [restore mapping and modes remain](evidence/cleanup114-manifest.json).

The [complete result index](evidence/publication-check-001.json) binds these results. No broader task checkbox is promoted. Complete native/P1–P8/Safety, all-language comparisons, full performance/lifecycle and independent release remain open. Next performance work must identify the remaining complete-commit cost with actual source/work measurements; removing another call is not sufficient evidence of a latency improvement.
