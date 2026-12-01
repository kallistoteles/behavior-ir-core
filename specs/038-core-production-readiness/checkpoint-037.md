# Checkpoint037 — retaining a constructed event's successful pure hash

**Result: the first fresh post-commit identity avoids repeated hashing, with exact observed behavior and lower diagnostic endpoint quantiles. The 100 ms target remains unmet.** The full production goal remains active with 10 of 37 task checkboxes complete. Source parent is published checkpoint036, `4cf5bd16350f9c28b1c3e01dd83cc9f9c25837fb`.

## Native change and correctness scope

Store previously computed an action event's hash directly, then recomputed the same pure result during the next fresh history query. The sole production change routes that initial digest through the existing two-entry successful full-record memo. Every history query still acquires actual backend records, compares complete records, and performs position, parent and captured-head checks. Mutable backend access retains its existing invalidation. An entry calculated before publication grants no acceptance or continuation authority.

[Exact source-frame evidence](evidence/constructed-history-source-001.json) checks that the complete Store source is unchanged after reversing this one call and two comment lines. Removing the single added feature test likewise reproduces the complete prior test source. Existing memo, read/error handling, authority and publication bodies are unchanged. This source fact and successful examples do not establish native/compiler/library/heap adequacy or whole P1–P8.

A genuine work-counter red observes one repeated document hash in legacy history and three in v2, at each of three post-commit positions. Complete independent expected HistoryRef and fresh head/current/parent reads still match. The final feature-enabled suite passes all ten history tests, including zero repeated hashes in those six cases, corruption, independent writers, failed fresh reads and the canonical hash domain. Its two changed source files exactly match the final source, including after formatting.

## Fresh complete-endpoint diagnostic

The [prospectively frozen pilot](inputs/constructed-history-pilot.json) uses the unchanged workload at 256 objects/history 8, with 8 warmups and 128 measured operations per cohort.

| Diagnostic cohort | p50 | p95 |
|---|---:|---:|
| Published036 executable, fresh run | 218.257 ms | 241.428 ms |
| Retain initial successful hash | 190.184 ms | 223.361 ms |

The observed reductions are approximately 12.9% and 7.5%. The cohorts are separately timed; they establish no causal gain or general product SLO. The baseline explicitly reuses the exact closed published036 executable and original build/source binding; it is a fresh measurement, not a fresh baseline compilation. The candidate is newly compiled and has a different executable digest. The master index checks matching complete project inputs, tools, hardware, release configuration, actual case arguments and the premeasurement plan binding.

All 420 non-timing original files are byte-identical. Both independent cold restarts return the exact original response without appending an event. [The comparison](evidence/constructed-history-cost-001.json) retains all timings and component medians; those medians are not additive. Full original-eight/Safety-inclusive costs, the complete lifecycle/matrix and the 100 ms target remain required.

## Full current-source validation

All-target/all-feature Store Clippy passes. [Canonical032](evidence/current-native-quality-014.json) passes all 13 unchanged stages with 1,981 Rust pass occurrences, zero failures, 34 preexisting ignores, 255 result groups and 42 Python checks. Its 1,627 native source inputs are rechecked after normal completion and complete process closure, without killed leftovers. Wall time is 1,555.389 seconds. Canonical031 retains its historical source scope for checkpoint036.

Separate fresh-context [Standards and Spec reviews](evidence/constructed-history-review-001.md) find no issues in the two native files. The extended control review reports zero hard standards violations, one possible nonblocking duplication smell in repeated closure predicates, and zero Spec findings. The current explicit checks remain in their frozen retained controllers; no extra production abstraction is introduced.

## Retention and remaining work

[Complete source retention](evidence/constructed-history-sources-001/index.json) covers all 22 new run input tables. The standard pilot archive maps 923 files to 463 verified payloads (5,259,352 archive bytes), including both complete projects, binaries, originals, timings and before/after source versions. A missing qualified test import, genuine work reds and the tracer's prelaunch path failure retain distinct outcomes.

The unchanged-executable syscall diagnostic also completes. Its 49,012 calls and 1.209 seconds of total syscall wall time cover genesis, history, establishment, reference and audits as well as two endpoint operations. They do not attribute individual commit cost. The successful attempt uses the exact Nix tracer path; [its result](evidence/commit-syscall-diagnosis-001.json) preserves that limited interpretation.

Cleanup115 verifies all 844 files against the published036 standard archive, then reclaims only those two closed raw output copies: 154,057,369 apparent bytes. [Exact modes and restore mapping](evidence/cleanup115-manifest.json) remain; restore those roots before historical raw-only readers. The current037 originals remain present. Phase19 and evidence128 resource conditions are unchanged.

[The complete result index](evidence/constructed-history-001.json) binds these results. No public API, format, identity, trust or finality changes. Complete native/P1–P8/Safety, all-language comparisons, full performance/lifecycle and independent release remain open. Next performance work must attribute the remaining complete-operation cost before selecting another optimization.
