# Immutable history record ownership

Core now shares complete immutable history records across backend reads and the bounded digest memo. Every backend read, error, integrity check and publication barrier still executes. Existing backend implementations use an additive default method that forwards their original record read; consumers needing mutation receive independent data. The [contract](contracts/shared-record-owner.md) describes the ownership argument and its limits.

The focused allocation test first failed with409 allocations for one immutable read; the candidate performs32 repeated reads with zero allocations. Three work/isolation/default-host tests and20 existing history/integrity controls pass. Independent [Standards and Spec reviews](evidence/shared-record-review065001.md) found no remaining material implementation finding; the test allocator's missing plan justification was supplied and reviewed. The review record also discloses an accidental unscoped Git-status invocation and uncertainty about excluded metadata access.

## Current-source quality

Canonical044 passes all13 unchanged stages:1,990 Rust pass occurrences,42 Python checks,150 public items and1,631 exact source inputs. [Quality018](evidence/current-native-quality-018.json) checks the six changed production files, one new test file and every unchanged input against quality017, plus complete focused/control source identity. The process tree/group closes empty, source remains unchanged and no resource stop or leftover kill occurs. Canonical042/043 retain their CacheGrowthLimit failures; they provide no complete quality acceptance.

## Fresh complete endpoint comparison

Both separately timed cohorts use the unchanged Session/Journal endpoint,256 objects, history8,8 warmups and128 measured operations with the same locked release flags/tools and current storage layout.

| Diagnostic | Unchanged051 baseline | Immutable-owner065 |
|---|---:|---:|
| Complete interval p50 |198.339ms|139.850ms|
| Complete interval p95 |221.456ms|152.016ms|
| Prepare interval p50 |47.898ms|32.817ms|
| Commit with recovery interval p50 |129.104ms|100.216ms|
| Delivery interval p50 |22.628ms|6.700ms|

The separately observed complete quantiles are29.49% and31.36% lower. This is diagnostic evidence from separate cohorts, not controlled causal attribution, a population SLO estimate or additive component accounting. The fresh baseline remains close to the historical051 result; qualified storage cleanup has not removed the Core latency miss.

[All420 original non-timing files match exactly](evidence/shared-record-endpoint-cost-065.json), including original responses, journals and recovery support. Both real process restarts recover the original response without append. All422 baseline files, including timings and restart results, remain in a roundtrip-verified93,684-byte standard archive after reclaiming their77,028,611-byte duplicate raw root. Restore its exact directories, files and modes before historical raw-only consumers.

## Allocation requests

The unchanged caller-only System allocation observer runs the same256-object/history8/two-operation case as064. [All17 original files match both prior baseline repetitions](evidence/acceptance-allocation-065.json). Regular allocation requests fall from81.85–82.21MB to63.47–63.83MB, and request counts fall from787,386–790,035 to600,444–603,139. Reallocations are recorded separately. These are cumulative request traffic, not live memory, unique bytes or actual copied bytes. Instrumented timings are not the uninstrumented cohort result.

Commit still requests45.5–45.8MB across434,826–436,716 allocations in the two probe operations. Together with its100.216ms diagnostic median, this identifies commit/recovery product construction as the next area to isolate; it does not prove which internal step causes the remaining time or allocation traffic.

## Remaining production requirements

The candidate misses the50/100ms target. The diagnostic endpoint still excludes full original-eight materialization and external Safety certification; complete lifecycle/matrix, generic native P1–P8/Safety correspondence and independent release remain required. Safe Rust's immutable ownership and exact native controls are not a complete actual-source mathematical refinement. Ordinary compiler/library assumptions remain the existing boundary; no verified-compiler project is introduced. No trust, identity, wire, finality or durability contract changes.

All15/37 completed task checkboxes retain their scope. Source/package checks and research publication receipts are separate from this native/performance checkpoint. This checkpoint is not a production-ready result.
