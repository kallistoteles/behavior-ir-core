# Checkpoint030 — actual invocation reuse and full-operation measurement

The production goal remains active. This increment reuses existing privately checked state on the real invocation path and removes one redundant historical-record parse. It does not complete the production specification.

## What changed

Fresh Store invocations now use the same PreparedSnapshot and module/request/parent-epoch-bound CheckedEvaluation as Store evaluation. Reads, archived replay and unsupported cases retain their existing routes. Already decoded owned JSON reaches the evaluator directly, preserving the original deep-context INVALID_INPUT result without adding a wire-parser limit.

Snapshot identity still reads the actual historical record and checks its position and result state. It then uses the existing bounded memo only after equality of the complete freshly read record. Required reads, performed errors, authorization, exact-parent CAS, event formats and finality remain.

## Actual reds and exact results

The original Session work-counter test preserves compared observations but rechecks up to2286 unrelated rows and256 full snapshot rows for two operations at population128. The new path performs two row decodes, zero unrelated validation and zero full snapshot validation across all six population/global-rule cases. Complete invocation, detached diagnostics, delivered bytes, commit/history/event and post-state comparisons match the reference.

A separate real LD8 control found two decision parses during prepare. Reusing the already established historical hash reduces this to one, with all seven backend record reads retained. The final control matches the endpoint seed:128 independent Parent/Child pairs. The earlier one-Parent/127-Child diagnostic is retained and is not described as the same data distribution.

One scoped failure was an incorrect fixture expectation (ERROR instead of the original INVALID_INPUT). It was corrected without a corresponding runtime repair. All failed runs retain their actual statuses.

## Complete endpoint pilot

Same frozen LD8 program,256 objects, initial history8, eight warmups and128 measured operations per cohort. Timed work includes request decode, actual Session preparation, durable support/commit and response file/directory synchronization and close. Reference/audit costs remain separately charged, exactly as in the original plan.

| Separately timed cohort | p50 ms | p95 ms |
|---|---:|---:|
| Published baseline004 |405.758|425.708|
| Invocation reuse030 |417.498|464.434|
| Invocation plus fresh-read-preserving hash reuse031 |336.762|370.104|

The first pilot did not improve total latency. The second observes about17% lower median and13% lower p95 than the separately timed baseline. These are diagnostic cohorts, not causal isolation or complete product latency acceptance. The100ms target remains unmet. This unchanged endpoint still excludes full original-eight/Safety certification; no whole-product claim follows.

Both candidates match all420 non-timing files byte-for-byte, including original responses, journal/support products and history. Each independent restart returns the exact original response and appends nothing. All samples, warmup products, binaries, build inputs, comparisons and every source input from both builds are retained in a standard6,215,400-byte tar/xz archive. Earlier source bytes are reconstructed only when they match every original build-manifest hash. See [the complete results index](evidence/invocation-reuse-001.json) and [retention manifest](evidence/invocation-pilots-001/manifest.json).

## Validation and resources

The unchanged thirteen-stage canonical025 passes:1949 Rust test pass occurrences,0 failures,34 preexisting ignored occurrences,252 result groups and31 Python tests. All1622 source inputs recheck exactly after full tree/group closure; no leftovers are killed. Final gate child/closure time is 1959.703 seconds. Store all-target/all-feature Clippy, Core/scoped integration checks, inventory controls and ten comparison-evidence rejection controls also pass. See [current native quality](evidence/current-native-quality-007.json).

Cold canonical024 remains an incomplete WallLimit result after1223 reported passes and no reported test failures. Compilation should have been prepared separately first. The entire unchanged warm025 command passes with the same2400-second child limit; it does not assemble a pass from partial runs. Phase13 prospectively extends the same original cumulative clock by7200 seconds to115200; all six clock/budget controls pass. Every earlier allocation and result is retained. Future broad source changes should prebuild both workspace and external-consumer test binaries before starting the whole gate.

The final canonical observation records89.5MB of artifacts,7.65GB cache and708MB temporary data, within the declared limits; root/data free space are15.14GB/4.23GB. No storage cleanup was needed for this increment. Protected historical artifacts remain untouched.

## Remaining production work

Native/P1–P8 and complete language correspondence, remaining raw invocation-document/migration-operation response integration, full observations/performance/lifecycle and independent release reproduction remain required. No broad task checkbox is promoted. The next measured hot path to examine is prepublication response reproduction: commit with recovery still takes about277ms in the031 cohort. Any reuse there must retain complete response reconstruction and the independent recipient's original verification contract.
