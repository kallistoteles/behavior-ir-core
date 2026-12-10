# Stage 179 — Journal commit and replay correspondence

Both drafts passed their hosted repository and consumer gates. The combined PR 44 tree is the candidate for the remaining release checks. Stage 160 remains the comparison baseline. The new source-bound check covers the order of the native commit, refresh and cache reuse, including a lost acknowledgment and a competing writer. [Combined draft](https://github.com/kallistoteles/behavior-ir-core/pull/44) · [Hosted results bound to exact trees](evidence/repository179/hosted.json)

## Journal result

Under the stable lock and immutable publication premises, an accepted live commit and re-reading its stored event run the same Memory cache update with the same full product. The source lowering checks the 11 structural product clauses, refresh-before-call, compare-and-set, physical publish callback, and cache update through the new head. The event reconstruction checks the recorded versions, removals and reference changes. The model also checks that refreshing a known replay prefix yields the same result as re-reading the whole prefix. [Exact Rust source binding](evidence/repository179/source.json) · [Lowering receipt](evidence/repository179/lowering.json)

| Case | Checked result |
| --- | --- |
| Publication refuses before a new entry becomes visible | The Memory update leaves its complete prior cache intact |
| A published event loses its acknowledgment | The Journal discards its advisory cache. Replay over the exact synchronized entry reconstructs the same committed cache |
| Two writes target the same parent | A refreshed second writer observes the winner's history identity and returns moved without an append, including the fixture where state identity stays equal |
| An invalid stored suffix is read | The Journal discards the cache and refuses the request |

Lean checked 14 roots with separate expected types. Moving the publication callback after cache installation and moving refresh after the callback both falsify their claimed laws in Lean. In the exact Store test executable, the unchanged native product test passed. The same test failed on a build that moves only the Memory publication callback after cache installation. It caught the changed private cache in the callback-error branch. [Kernel results](evidence/repository179/proof.json) · [Native ordering control](evidence/repository179/native-control.json) · [Independent audit](evidence/repository179/audit.json)

The model takes the previously tested writer and reader barriers and the stable lock as physical premises. It treats the deterministic native index functions, exact canonical encoding and decoding, digest and accumulator calculations, and initial legal creation as representation inputs. The result establishes the same update and replay order for related inputs. The field-index and reference-index representation laws, full creation/retry correspondence, compiler refinement and device behavior remain open. The archive retains the initial extractor binder mismatch and three Lean development runs, including the corrected concrete index total. [Stage 177 physical writer check](status-177-journal-staging-ownership.md) · [Archive](evidence/repository179/archive-index.json)

## Hosted results

| Draft | Repository Rust passes | Python checks | External consumer passes |
| --- | ---: | ---: | ---: |
| Journal-only PR 43 | 2,002 | 42 | 143 |
| Combined PR 44 | 2,003 | 42 | 143 |

Both repository jobs completed all 13 stages with zero test failures and 34 pre-existing ignored Rust occurrences. In both runs, the two hosted jobs checked out the same GitHub merge commit. Each merge tree equals the corresponding draft tree and has the selected Stage 160 commit and that draft as its two parents. [PR 43 run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48480197009) · [PR 44 run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48482029418) · [Checkout verification](evidence/repository179/hosted.json)

The combined candidate is `1147eeb8f6c2615618512c0b2a0a41e537ac126b`, tree `5f62f11a6a3b963be1ce3b8405a27ce98aee449e`. Stage 178 recorded its exact compatibility and scoped latency results. The complete production acceptance still requires physical qualification, all-language coverage, and the remaining source correspondence. The acceptance ledger remains at 15 of 52 completed tasks. [Combined measurements](status-178-combined-journal-and-replay.md) · [Production-readiness ledger](readiness.md)
