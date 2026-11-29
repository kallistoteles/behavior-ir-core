# Typed kernel architecture checkpoint — Rework

The bounded checkpoint is finished with **Rework**. The runtime ownership is
clearer and the exercised results match original Core. The complete actual-code
proof is still missing, and large-population transitions remain too expensive
for the intended millisecond direction. **This does not complete036 or refute
incremental validity.**

The agreed [checkpoint](../architecture-complexity-checkpoint-20261128.md)
explicitly says: “Reconsider the method if source correspondence remains open”.
That trigger applies. We stop this implementation series and request a new
architecture/method decision; we have not exhausted or reset its investment caps.

## What we built

The real measured worker now uses three responsibilities:

* Existing `Ground` owns the session, Store and private authority.
* A [175-line typed kernel](../../../../experiments/transition-study036/src/views/kernel.rs)
  owns Parent/Child rows, Child revisions, active-child membership and a history
  binding. It contains no JSON, I/O or clocks.
* [Views](../../../../experiments/transition-study036/src/views.rs) normalizes
  original records and checks actual commit receipts before confirming a staged
  update. Original invocation, commit and complete-observation code remains shared.

Views no longer retains its own full `EntityVersion` map. Child revision was the
only field it needed from that duplicate map during confirmation, so the revision
now lives in the typed Child row. Full payloads and metadata remain in Store.
We rejected a proposed point read before implementation because it would add an
unnecessary backend dependency and error path.

This is simpler ownership, not a claim that the entire system is175 lines or that
fewer source lines prove lower complexity. The Core version cache, original
engine, authority and output machinery still exist. R/GV measurements compare
the combined reuse mechanisms; they do not isolate this refactor's speed effect.

## Gates

| Gate | Result |
| --- | --- |
| C1: frozen seam, dependencies and checked expected native theorem type | **Partial.** The interface and B01–B10 mapping are written; a source-derived worker inventory is retained. A complete classified dependency relation and independently checked end-to-end Lean type were not established. |
| C2: actual candidate and discriminating controls | Passed within the declared native scope. |
| C3: general actual-code exactness, fallback and eight observations | **Unestablished.** No general native theorem, expected-type/axiom acceptance or fresh-kernel end-to-end result was obtained. |
| C4: complete bytes and lifecycle/fault controls | Passed for the scoped controls and exercised cases. |
| C5: fixed diagnostic pilots | Completed32 observations and64 complete output comparisons. No primary slot or p95 claim. |
| C6: evidenced decision and cumulative accounting | This result, source, data and evidence index provide the closing decision. |

The [seam](seam.md) maps every B01–B10 obligation to actual functions. Neither
the existing twenty helper roots nor finite tests are promoted to C3. The
original036 specification and153-task contract remain unchanged:65/153 tasks,
no accepted primary timing/diagnostic/reproduction slots, and no product adoption.

## Runtime evidence

Actual612 passed **77 tests**:10 protocol tests and67 selected development tests.
The scope includes exactness, original-oracle/source binding, lifecycle, output
failure, mechanisms, operations, session/recovery and Views controls. Fmt/Clippy,
optimized worker/oracle builds and real configuration rejection checks passed.
There were also12 physical complete-original-byte comparisons across R/GV/B.

Actual613 rebuilt the actual kernel with its installed Child phase changed from
Terminal to Active. The complete-original-observation test rejected it: three
Views tests passed and one failed. This is a runtime semantic canary, not a
successful native-proof mutation test. Exact passing612 kernel bytes were
restored afterward and all current Rust/fixture sources were checked against
the passing frozen subject again at closure.

The fault scope includes missing/refused/unsupported requests, stale subject or
writer, conflict, lost acknowledgement, restart/reacquisition and delivery
failures. See [controls](native-controls.md) and the exact counts and retained
source/executable identities in [evidence-index.json](evidence-index.json).
These are scoped controls, not the full036 quality/reproduction matrix.

## Measured complete transitions

Diagnostic medians from three timing observations per role/cell; milliseconds.
Each observation starts a fresh worker and acquires its program/state/history,
then delivers a changed finish followed by an unchanged-content finish.

| Population N | History H | Changed R / GV | Repeated R / GV | Direct pair R / GV |
| --- | --- | --- | --- | --- |
| 2 | 8 | 43.5 / 37.3 | 37.7 / 32.3 | 81.7 / 70.1 |
| 64 | 8 | 289.3 / 235.7 | 308.8 / 264.0 | 596.2 / 503.1 |
| 256 | 8 | 1,227.8 / 898.4 | 1,234.8 / 1,003.2 | 2,469.4 / 1,908.8 |
| 2 | 128 | 42.4 / 36.7 | 39.3 / 33.5 | 82.4 / 70.8 |

Pair intervals are directly measured, not sums of separately calculated medians.
The256-object pair is about23% faster with GV, but still takes about1.91 seconds.
This does not establish product latency quantiles or the millisecond objective.
There is no new performance threshold selected after these results.

Fresh acquisition and cold program establishment are separate costs. Seconds:

| N / H | State/history acquisition R / GV | Worker API entry through ready R / GV |
| --- | --- | --- |
| 2 / 8 | 0.518 / 0.524 | 73.486 / 75.344 |
| 64 / 8 | 3.553 / 3.644 | 76.603 / 75.694 |
| 256 / 8 | 13.223 / 13.236 | 84.019 / 84.072 |
| 2 / 128 | 7.401 / 7.664 | 77.139 / 78.110 |

Pre-session setup includes the actual fresh immutable Safety-program recheck,
input/context validation and provenance checks. Their individual costs are not
isolated here. The cold interval is not an established-session operation, and
OS process/loader time is separately retained in controller process timings.
An earlier commentary attribution of this entire interval to provenance alone
was too narrow; this source-checked description supersedes it.

Every pilot output matched the unpatched original oracle by complete byte size
and SHA-256. Final original Safety audits passed, and GV views matched independent
reconstruction. The closed pilot had exit0, unchanged source/data bindings, empty
tree/group and agreeing incremental/independent storage inventories.

The [raw32-row dataset](pilot-results.json) retains separate timing and diagnostic
records, counters, interval details, output identities and resource snapshots.
[pilot-summary.json](pilot-summary.json) contains the aggregates. The pilot001
launcher-parent failure and002 storage-observer stop remain in the evidence;
003 reused their completed, byte-bound preparation without weakening the observer.

## Where the remaining cost is

In D3/GV timing1, the semantic interval was20.85 ms while the complete operation
was898.38 ms. Recorded exclusive buckets included293.36 ms for canonical/output
identity work and199.97 ms for other commit work. Total accounted native time
was520.91 ms; the remaining377.47 ms is outside that accounting. We do not label
all of the remainder serialization or claim a causal decomposition from one run.

The separate D3/GV diagnostic reports:

* Zero measured canonical row walks, unrelated semantic-row checks, per-operation
  view seeding and prefix-decision visits. Prepared invocations and view
  confirmations actually occurred; the changed canonical version received one
  point update and the repeated operation added no further version point update.
* Complete outputs of472,056 and471,474 bytes, totaling943,530 bytes per pair.
* Unbuffered delivery with154,896 and154,695 underlying writes respectively.
  This is an implementation cost worth separating from semantic maintenance.
* Continued population-sized observation/template work and record/identity
  processing. The document-JSON byte counter is **not** an exact SHA-input count.

Output size requires byte work, but does not imply that hundreds of milliseconds
are necessary. The experiment neither isolates a buffering speedup nor proves
that faster exact encoding/hashing is impossible. Full observations, canonical
history/identity construction, commit processing, reconstruction and delivery
remain concrete costs. Initial replay and fresh program verification are other
lifecycle costs. Process RSS snapshots are retained; exact per-component owned
memory, allocated/copied bytes and shared-adjusted peaks remain unavailable.

## Actual native proof diagnosis

Actual614 requested the real worker entry path and bodies from all five Behavior
crates. It stopped at the unchanged4GiB host-available floor before producing a
completed IR/result. Source validation and final closure/storage checks passed.
This is a resource stop, not a semantic or completed translation counterexample.

Actual615 retained the same worker entry path using the existing worker-entrypoints
preset, leaving external Core calls visible and unproved. Charon exited0 with
`has_errors=false`. It retained81,512,941 bytes of raw IR, a name-only normalized
IR and a37,868,026-byte dependency inventory. The inventory has956 function
declarations:458 with bodies,498 opaque/absent, and78 unresolved call sites.
These are compiler inventory counts, not a complete dynamic-dispatch proof or
an estimate of intrinsic proof difficulty. Core nodes are not admitted primitives.

Aeneas emitted actual diagnostics for, among other things:

* Early returns inside loops in required `session::run`.
* Borrow abstraction failure in `Views::owner` on the transition selection path.
* Unsupported nested borrows in `session::record_failure`.
* A context mismatch at `run_v2::execute_session_case`.
* JSON/recovery and resource-reporting functions, including some harness code
  outside the core transition; those alone would not refute the architecture.

The translator was then interrupted by **HostAvailableFloor**, not a recorded
normal translator exit. Its last resource sample had4,275,040,256 host-available
bytes, below the4,294,967,296 floor. Actual615's source validation passed, the
process tree/group emptied and final storage inventories agreed. No completed
extraction result or end-to-end kernel theorem is claimed. More memory could
permit more diagnostics; it would not itself resolve the already reported source
support gaps or establish the missing native bridges.

[native-closure-result.json](native-closure-result.json) binds the actual raw IR,
inventory, diagnostics and166 relevant worker declarations to retained hashes.
The [prospective scope correction](native-closure-plan.md) explains exactly what
was and was not included. Both trial configurations are preserved under inputs;
the previous default extraction configuration has been restored. No resource,
receipt-read or IR limit was raised, and no new general toolchain was built.

## Owners and required invariants

These are the invariants the complete native proof must establish. Passing
finite audits does not turn them into general implementation theorems.

| Representation | Owner | Required invariant/update boundary |
| --- | --- | --- |
| Canonical records and head | Original Store/Capture | Exact original accepted commit and full metadata at the confirmed head. |
| Core version cache | Store | Equals canonical versions for its bound history; changes only with confirmed updates or reconstruction. |
| MuHash state accumulator | Original Store | Represents the exact canonical active versions under the original identity scheme; unchanged implementation. |
| Immutable checked program | CheckedProgram | Exact module/policy/analysis and genuine accepted Safety evidence; reuse only for the identical program subject. |
| Reusable authority | Ground | Exact private subject, writer/epoch and confirmed head with established validity; uncertainty revokes reuse. |
| Prepared query/template state | Existing Store/evaluator | Equal fresh semantics with complete dependencies and current bindings; never an independent source of authority. |
| Typed Parent/Child rows | Kernel | Exact canonical projection, including Child revision and owner; active children have an Open existing parent. |
| Active-child index | Kernel | Every parent bucket contains exactly its Active children. |
| Trusted history binding | Kernel | Matches the confirmed subject; advances only after the adapter checks the actual receipt and exact changes. |
| Staged finish | Transient adapter value | Bound old Child and exact parent history; staging grants no authority and cannot install itself. |

Full observation values are materialized through the original observation/output
path; they are not a second independently authoritative state. The removal of
Views' full version map does not remove the original Store's cache or its proof
obligation. No uncertainty is repaired by trusting imported equal-looking content.

## Budget, storage and reproducibility

[budget.json](budget.json) records5.36 engineering hours, including1.77 tooling
hours, as of its publication snapshot. All elapsed time, including waits, is
conservatively charged; repairs/cleanup/builds never reset the budget. A further
30-minute publication reserve yields upper bounds of5.86 and2.27 hours, within
the16/4-hour ceilings. Stopping is the predeclared open-correspondence trigger,
not an assertion that the caps were exhausted.

Four qualified closed-cache operations reclaimed1,912,721,237 unique bytes and
retained576,044,072 bytes of verified lossless archives: net1,336,677,165 bytes
after archive retention. Subsequent builds/pilots consumed some headroom. Cleanup
preserved historical evidence, handled the new compiler-directory inode as a new
registered epoch, and did not touch shared SDKs or protected/unqualified caches.
Failed preflight/registration/launcher attempts remain recorded and charged.

Passing R/GV/B/oracle executables are retained separately by hash. A later Cargo
canary build can overwrite same-named test binaries in its shared compiler cache;
we do not claim all positive612 test-binary generations were retained there.
Independent full reproduction and the canonical whole036 quality gate remain
unestablished. Raw external artifacts require the retained private/future-evidence
roots; Git contains the source, complete pilot data and hash-bound index, not
every SDK, archive or large IR blob.

## Requested next decision

Retain the typed kernel and the positive reuse evidence as research assets.
Do not continue expanding the current full native-extraction/compatibility
pipeline automatically. We now have evidence of both its proof integration cost
and the remaining complete-transition cost; more helper successes would not
answer either gate by themselves.

**Recommendation: authorize an architecture/method decision before more
implementation.** Define the small normative semantic/proof boundary, its native
adapters, and which complete observations are required synchronously versus
exactly reconstructable for audit. Any new endpoint/identity/delivery/trust
contract must be explicit and separately approved; this checkpoint changes none.
Alternatively, explicitly retain the current full contract and fund its remaining
native support/composition obligations with a new bounded plan.

The current result gives no approval for a new crypto backend, weaker semantics,
production integration, Q6, an automatic budget extension or a claim that Core is done.
