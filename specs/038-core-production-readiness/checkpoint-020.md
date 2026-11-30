# Checkpoint020 — durable endpoint baseline

**Core is not production ready.** All512 measured current-source action transitions and four fresh-process recoveries passed exact comparisons, but256-object cells miss the latency target by roughly an order of magnitude. This is a production-profile diagnostic baseline, not full endpoint/Safety/correspondence acceptance.

| Objects | Initial history | Transition p50 ms | Transition p95 ms | Establishment ms | Restart ms |
|---:|---:|---:|---:|---:|---:|
| 2 | 8 | 45.879 | 85.776 | 90.581 | 1607.631 |
| 256 | 8 | 892.501 | 974.942 | 2694.316 | 43511.891 |
| 2 | 128 | 45.273 | 53.429 | 1405.785 | 3025.968 |
| 256 | 128 | 960.443 | 1022.569 | 38830.387 | 77200.614 |

Each cell has8 warmups and128 serial measured operations. Quantiles use observed nearest ranks; these are not statistical product guarantees. The cells start at the named history length, then append real transitions. Measured positions are17–144 or137–264, not a fixed history length. Each finish/activate changes exactly Child c0000;256 objects means128 parents and128 children. Warmup, history acquisition, establishment, separate reference/audit, final full seed comparison and restart are recorded separately. Amortization records establishment plus the first1/8/32/128 native operations, including the warmup portion; it excludes fixture/reference/audit time.

The timed boundary includes request decoding, real Session.prepare, commit_with_recovery and Session.deliver to a file and directory fsync sink, followed by close. It checks the exact InvocationRecord response, full HistoryRef, complete stored TransitionRecord/head and RecoveryRecord bundle/observation against a separate current-source InMemory Store with identical genesis. Final exported seeds are identical. All recovery processes reproduce the last original response and append no event. The diagnostic in-memory reference is not an independently verified semantic implementation.

The declared release build uses optimization3, overflow checks enabled, debug assertions disabled, no LTO,16 codegen units, generic x86-64 target and one CPU. Actual compiler commands retain the flags; the failed first harness build and corrected fresh project are both preserved. The machine is Intel Xeon X5670 at2.93GHz, Linux6.18.55; measurement storage is ext4 on /dev/vda2, rw/relatime. Filesystem/device durability premises remain explicit; these observations do not certify power-loss behavior.

At256 objects/history8 the phase medians are282.933ms prepare,522.014ms commit_with_recovery and87.342ms delivery. At history128 they are280.660,537.752 and92.944ms. Component medians are not additive decompositions of the total median. The full response is104336 or104774 bytes in measured operations. The source still clones/hashes full current and parent events in Store::history_with_head; RecoveryProvenance::capture still serializes/admit-checks the program and reconstructs the original response on every operation. These are source observations, not isolated causal cost measurements.

Full original-eight materialization, external behavior-models Safety certification, all other actions/reads/refusals/migrations/policies, native source-mathematics correspondence, invalidation/memory acceptance and independent final release reproduction remain required. The earlier035 study already used release and measured a different in-memory/full-eight/Safety boundary; no apples-to-apples improvement or regression percentage is inferred here. T030–T032 remain unchecked.

The prospectively declared phase6 extends the original cumulative engineering clock by7200 seconds, without resetting prior work. A source-bound resource amendment changes only data admission/stop free-space reserves from4GiB to3.75GiB, providing256MiB for bounded evidence/publication; memory/cache/temp/evidence/root-floor/CPU/per-job limits retain their values. Six allocation, seven profile and eight protocol tests pass; the actual earlier red outcomes remain.

The standard tar/xz archive retains2026 exact files as1652 unique members in2956348 bytes, including both harness projects/build logs, the successful executable and all five complete smoke/matrix journal/support/response/restart sets. Packing and publication check every member and private source hash/mode. All22 controlled jobs are terminal with empty trees/groups and unchanged native inputs. Four genuine red attempts remain failures: allocation/profile/protocol before implementation and the first harness import build. No runtime source changed; canonical012 remains the current native quality baseline.

Next: replace repeated physical work only where exact subject and immutable-history premises permit reuse, preserve complete original identities/observations, and compare against this frozen baseline before promotion. Broader P1–P8, language, coverage and release tasks remain the production objective. No fallback trust/finality contract or deployment is introduced.

[Machine-readable source/build/profile/timing/receipt results](evidence/endpoint-baseline-001.json) · [Complete archive manifest](evidence/endpoint-baseline-001/manifest.json) · [Frozen workload](inputs/performance-baseline-001.json)
