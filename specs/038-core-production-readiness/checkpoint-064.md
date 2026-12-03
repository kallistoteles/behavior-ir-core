# Checkpoint064 — allocation traffic in complete acceptance products

**Fresh unchanged-source endpoint runs still miss100ms. A separate caller-instrumented executable observes roughly82MB of successful allocation requests per transition, concentrated in prepare and commit.** All17 original non-timing products match across both baseline repetitions and the instrumented run. This locates an important ownership/reconstruction investigation; it establishes neither a causal attribution nor a runtime improvement. Production readiness remains open, with15/37 tasks closed.

## Fresh latency failure

The source-bound051 release executable is explicitly reused, SHA256 `33fc94832fc87be4023d41600094f02a3a287afa9209f09dd31efe343ea87b94`. Its actual executable/build subject, pinned release flags and compiled source table are rechecked against current native quality017 and all1,630 unchanged native inputs. Both fresh roots use256 objects, initial history8, no warmups and two operations, alternating finish/activate on one object.

| Fresh cohort | First operation | Second operation |
|---|---:|---:|
| Baseline1 |175.506ms|174.864ms|
| Baseline2 |237.819ms|197.451ms|

Both independently supervised budget commands return1 because the observed operations exceed100ms. They close without a resource stop or native source change. These four observations are not new p50/p95 distributions. The existing diagnostic measures the Session/Journal path with original response, history, record and support checks; reference/audit work is charged separately. Full original-eight materialization and external Safety certification remain excluded, so this is not complete product qualification.

The repeatable failing command is `acceptance_products_diagnosis.py budget baseline1` under the retained runner/profile; its exact absolute argv and original failure are in `acceptance-products-baseline1-budget001/receipt.json`. A matching second root/verdict distinguishes a reproducible miss from one exceptional timing sample.

## Where allocation traffic occurs

The new executable keeps all production source bytes unchanged. Six reversible caller edits take snapshots around prepare, commit and delivery and add diagnostics outside those intervals. Its process-wide allocator forwards alloc/alloc_zeroed/realloc/dealloc to `System`, counting successful allocation and reallocation requests without allocating observer data. An executed Vec allocation/growth canary checks both counters before the native workload. The exact before/after caller frame, complete probe, build inputs, binary and original products are retained.

| Interval | Allocation calls, two observations | Allocated bytes, two observations |
|---|---:|---:|
| Prepare |238,265 /239,047|25,106,560 /25,197,231|
| Commit with recovery |528,296 /530,163|54,697,265 /54,964,116|
| Delivery |20,825 /20,825|2,050,705 /2,050,705|

Regular allocations total787,386 /790,035 calls and81,854,530 /82,212,052 requested bytes. Reallocations separately request10,020,282 /9,993,919 bytes. These are cumulative request traffic, not live memory, unique data, actual copied bytes or proof that every allocation is redundant. Atomics change timing; the instrumented305.221 /277.247ms observations are diagnostic overhead-bearing results, not a new product latency estimate.

All17 complete non-timing files are byte-identical across the two original roots and the instrumented root. The actual native harness also compares each response, history, record, support and final state against the original Store route. No same-type/wrong-result substitution or ignored original byte mismatch is accepted. These finite checks are not general native P1–P8/Safety or a Rust allocator/library/compiler theorem.

## Failures, resources and retention

The first probe build stops at CacheGrowthLimit with unchanged source and closed owned tree/group. It produces no accepted allocation measurement or build result. Its prepared project and terminal failure remain; the controller was killed before it wrote its buffered Cargo subprocess logs. An independently named retry uses the exact same84-dependency lock and workload. The retry controller differs only at five recorded path/run-name substitutions; source reconstruction checks the complete frame. Build002, run002 and the full comparison close0.

Qualified preservation frees35,918,310bytes by fully checked standard gzip of four closed Native049 exports. Another15,087,856-byte duplicate raw expression export is removed only after matching its complete retained tar member, Git-pinned manifest/archive and private mirror. That older expression run remains -9/CacheGrowthLimit. Original bytes, modes, ownership and per-path restoration times remain in the ledgers. Three preparation failures retain their controllers and diagnostics; no raw export is unlinked until qualification succeeds. Restore the exact raw paths/metadata before historical consumers. No protected parameter artifact, excluded oversized MIR, unrelated PID or current application/probe library is touched.

Phase38 prospectively extends cumulative engineering eligibility288000→295200seconds, retaining the original goal, UTC/monotonic clocks, boot/repair identity, exact phase37 predecessor and every other resource bound. The actual old-selector red precedes the three exact adapter edits and six passing chain/identity/forgery/budget/default/expiry controls. No failed run is promoted.

The [standard archive](https://github.com/kallistoteles/behavior-ir-core/blob/b955dfa5965df05564ac590c200963b10935d341/specs/038-core-production-readiness/evidence/acceptance-products-pilot-064/inputs.tar.xz) retains104 complete members in2,607,640bytes, SHA256 `76d1e097bd2d79ea4576ab99f9b5cc04a6c1ac0228b98de816eeeb010ec38cff`. The gzip JSON manifest records every member and private directory mode; full sources, actual probe executable, build inputs/produced logs, all original products, control frames and preparation diagnostics remain. Reproducible target caches are excluded. Unchanged production source is pinned to Git `75b563f49e92d957b441d6b56d9ff6cc0937722a` and the complete native input manifest. Every member is roundtrip checked, and omission/corruption controls reject.

Supervised `acceptance-products-final001` rederives both baseline failures, the allocation subject/results, full product comparisons, retry and phase frames, complete archive and export restoration, plus applicable native quality017. It closes0 with unchanged source and empty owned tree/group. The prior canonical041 gate remains applicable:13 completed stages,1,987 Rust pass occurrences,42 Python checks and1,630 rechecked native inputs. Native tests are not rerun for caller-only diagnostic changes.

## Next implementation decision

Prepare and commit dominate this allocation observation. The next controlled source candidate should test whether immutable acceptance products can retain one owner across existing internal consumers, preserving every actual backend read, integrity/error check, hash/observation byte, publication barrier and retry rule. Existing malformed/changing-backend controls must still discriminate failures; sharing an immutable object must confer no new authority. The before/after experiment must measure both allocation traffic and the original complete endpoint with distinct source-bound executables.

Allocation traffic alone cannot select a safe shortcut or prove a latency saving. Physical publication still needs separate measurement; earlier inclusive publication timers are not isolated sync cost. Generic admitted evaluation, full actual-source P1–P8/Safety, original-eight/performance/lifecycle and independent release remain required. No runtime change or task completion follows from this diagnosis.
