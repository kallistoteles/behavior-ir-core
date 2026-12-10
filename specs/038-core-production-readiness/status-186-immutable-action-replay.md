# Stage 186 — Reuse archived checks for the same immutable action

Draft PR 45 reduced fresh-process recovery by **11.5–14.0%** in the three 256-object pairs against PR 44. Every process returned the original reply and left the journal intact, including its event and support files. PR 44 remains the qualification candidate. [Draft PR 45](https://github.com/kallistoteles/behavior-ir-core/pull/45) · [Independent audit](evidence/replay-check186/audit.json)

## Fresh-process recovery

| Objects | Events at restart | Order | PR 44 | PR 45 |
| ---: | ---: | --- | ---: | ---: |
| 2 | 256 | PR 44 first | 1.177 s | 1.158 s |
| 256 | 136 | PR 44 first | 11.569 s | 9.955 s |
| 256 | 256 | PR 45 first | 21.322 s | 18.876 s |
| 256 | 256 | PR 44 first | 21.365 s | 18.517 s |

The two exact binaries opened separate copies of the same previously validated prefix, established a Session, recovered the existing operation and wrote its original bytes. The controller checked every journal and support file after delivery. Each pair is a diagnostic observation on tmpfs with no page-cache eviction. These timings do not qualify physical storage or estimate production latency quantiles. [Frozen workload, builds and raw replies](evidence/replay-check186/archive-index.json)

## What is reused

The range check already validates the v2 action’s exact bundle, archive authorization and derived event hash. It now retains a weak reference to the immutable record and the derived hash for up to 1,024 successful actions. Data replay still reads each record again. The same live owner permits reuse. A different owner, missing record or read failure takes the original checking or error path. This cache neither holds the records live nor survives the replay. Legacy records and migrations follow the original validation path. The data and behavior phases still reproduce their respective results. Startup still visits every event, so recovery cost continues to grow with history length. [Exact patch](evidence/replay-check186/candidate.patch)

The initial implementation changed which Backend method performed the read. The unchanged adapter control observed zero original calls where two were expected. PR 45 uses a hidden Backend method whose default calls the original `record` method. Memory and Journal can share the native immutable owner. The 15 checked reports and read counts match PR 44, including missing later reads, later read errors, altered archived content and legacy replay. A separate native Journal probe confirms that repeated reads of the stored event share one owner and a separately acquired copy has a different owner. [Source and control evidence](evidence/replay-check186/archive-index.json)

Eight Lean roots check the scoped reuse law, including original error reporting, the same-owner premise and preservation of the state checks after a hit. Two Lean counterexamples reject using a prior result for a different owner or a failed read. The proof assumes immutable Rust ownership and deterministic verification under the Store’s immutable genesis and identity. Complete P7 and P8 composition and the physical release qualification remain open. [Source review](evidence/replay-check186/source-check.json) · [Kernel receipt](evidence/replay-check186/proof.json)

## Candidate verification

The unchanged local replay, command replay, migration, Session and Journal suites returned 67 active passes and one pre-existing ignored stress case. Two local supervisor attempts stopped on the wrong scratch mount assertion and an incorrect Journal test target name. The corrected controls ran against the same candidate library. The hosted consumer job passed on the exact draft merge tree. The hosted repository gate was running at this report’s cutoff. [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48500211639) · [Hosted receipt](evidence/replay-check186/hosted.json)
