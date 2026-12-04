# Checkpoint 077 — where current commit and delivery time goes

**Core is not production ready. Production Rust is unchanged.** This short diagnosis uses the exact 076 executable and Native subject. It preserves complete observations and recovery while measuring persistence barriers. It does not replace the 128-sample resident measurements or close any production task.

## Findings

Two cold measured operations per case, history 8, no warmup. These small-sample quantiles describe the probes; tracing perturbs timing.

| Population / mode | p50 | p95 |
| --- | --- | --- |
| 2, ordinary | 66.016 ms | 97.512 ms |
| 256, ordinary | 172.772 ms | 176.085 ms |
| 256, traced | 181.040 ms | 209.474 ms |

The small cold case also misses the p50 target. It is not a warmed positive control. The larger warmed 076 cells still supply the existing performance conclusion: the 50/100 ms targets remain missed.

Across the two traced large operations:

| Interval or call group | Total |
| --- | --- |
| Commit with recovery | 272.863 ms |
| Recovery-support publication syncs | 65.774 ms |
| Transition publication syncs | 44.492 ms |
| Delivery interval | 52.990 ms |
| Delivery file/directory syncs | 46.574 ms |
| Later direct record-read syncs, separately classified | 50.353 ms |

Support and transition syncs account for **40.4%** of measured commit/recovery time. Delivery syncs account for **87.9%** of measured delivery time. These sums use disjoint operation intervals and explicit path roles, not sums of medians. Rename costs remain separately retained.

The remaining commit interval is not a CPU measurement: it includes untraced I/O, scheduling and instrumentation as well as computation. The trace cannot be causally subtracted from the ordinary run, and the observations establish no general filesystem or latency lower bound.

## Exactness and evidence

All six actual/reference pairs preserve the eight complete original products and original Safety outcomes. All 22 non-timing files match between ordinary and traced large runs. Three actual new-process restarts return exact original responses without append. No durability barrier, provenance check, authority check or Core observation changed.

The executable SHA256 remains `2915663466045c4a2668d801a553c466978624e8481c188f322523ed3042c667`; Native subject remains `a11f79827cc6223e367090b0ddf55fb0de2c3fe4d528c2bf1fdbc1317ef7efbe`. [Quality 021](evidence/current-native-quality-021.json) remains applicable to the unchanged 1,631 Native inputs. This study does not rerun or expand its formal scope.

[The complete transport](evidence/commit-diagnosis-077/index.json) maps 130 files to 83 whole payloads. Its archive is 109,852 bytes, SHA256 `ae0d3573b0a99ff970bc301f0b888a092e9bdcf4c69660ef6e70f66e0d217eaa`. Standard gzip reconstruction reproduces every normalized original exactly. It includes all three cohorts, trace, commands, results, original failed receipts, parser controls, source references and current Native manifest. The executable and full build/source basis remain retained by study 076; this package is not independent release reproduction.

[Public-only validation](evidence/commit-diagnosis-public-validation-077.json) reconstructs the six pairs, 22 matching files and three recoveries without private experiment paths. It recomputes quantiles, trace classification and timing sums. Its four controls check the genuine package, an altered derived barrier cost, malformed Boolean warmup metadata and a Boolean substituted for an exit status. Both malformed-type controls genuinely failed before strict integer checks were added; all four then passed. [Control evidence](evidence/commit-diagnosis-public-controls-077-002.json) preserves that distinction.

## Failed analysis and resource controls

The ordinary collector exits 1 because its diagnostic latency targets are missed, while its Native executions, independent original checks and recoveries exit 0. The traced collector also retains exit 1: the historical parser did not recognize complete-observation directory barriers. Its Native execution, original comparison and recovery all succeeded.

The new parser accepts the complete trace and distinguishes temporary-file/rename event publication from later direct record-read syncs. Two genuine regression controls failed against the historical parser, then passed against the new parser. No calls were dropped from the actual complete trace. The historical parser and failed receipt remain unchanged.

An expired phase-51 retention attempt stopped before creating a package. A phase-52 continuation preserves every original clock/boot/repair field and the complete predecessor hash chain; six bounded bootstrap controls pass. Every physical and per-run limit remains unchanged.

The first broad evidence-sharing proposal was rejected before apply because closure eligibility and fresh metadata checks were insufficient. The replacement names only 18 terminal producers and their exact recorder snapshots. Closure/receipt hashes, complete standalone inode groups, byte equality, fresh mode/owner/inode/link checks and full durable restoration material precede linking. Four guard controls and separate Spec/Standards source reviews pass. Every original path and full byte remains; independent inode/timestamp-sensitive use requires the recorded restoration. The action reclaims 855,950 data bytes without changing producer outcomes.

## Architectural implication and next test

Optimizing the delivery formatter alone has limited room in this traced case. Commit/recovery needs investigation of both reconstruction/materialization and physical publication.

The next computation profile must bind the current Native source and isolate provenance replay, Store rederivation, record copying/encoding/hashing and publication serialization. The older 075 spans bind an older source and are not current measurements.

A separate storage candidate could investigate publishing an accepted transition and its complete recovery data in one atomic durable record. That is a versioned backend/protocol question, not an already approved optimization. It must preserve exact Core identities and observations, validation/error precedence, refused-operation recovery, uncertain acknowledgements, prefix establishment, concurrent-writer behavior and compatibility. The existing LegacySync and finality contracts remain in force. Fewer barriers cannot be claimed compatible without proving those obligations.

Full language coverage, actual-source P1–P8, lifecycle/failure qualification, complete cost accounting and fresh independent release reproduction remain open. All 15 completed and 37 open tasks remain unchanged.
