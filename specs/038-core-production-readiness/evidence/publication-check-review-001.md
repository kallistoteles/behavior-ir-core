# Read-only review of the physical publication refactor

Fixed point: published `880695f885db27d525dd9e8ad0be79d11b79011f`. Changes are uncommitted working-tree changes; the review used `git diff 880695f885db27d525dd9e8ad0be79d11b79011f -- crates/behavior-store/src/memory.rs crates/behavior-store/src/journal.rs`. There are no commits after that fixed point yet. The code-review skill's three-dot committed comparison would omit this WIP, so the working-tree comparison was used explicitly. Two fresh-context agents reviewed the axes separately on2026-12-01. No edits, builds, tests or git mutations were performed by reviewers.

## Standards

No findings.

**Hard documented-standard violations:** None identified. In memory.rs:148, `commit_with_publication` retains the complete product guard, returns immediately on `HeadMoved`, propagates publication errors, then executes the unchanged cache/index application. This satisfies the obligation-preservation rule in ARCHITECTURE.md:108 and the atomic-update contract in docs/persistence.md:60.

The callback in journal.rs:442 remains inside `with_cache`; its existing mutex and filesystem lock span refresh, validation, publication and cache application (journal.rs:264). Publication and error handling remain unchanged.

New tests cover one guard invocation in both history formats and guard/callback/application ordering, including unchanged cache representation on failure. They support Constitution III's unit-test requirement. Test-first chronology cannot be established from the final diff alone; that is an evidence limit, not a demonstrated violation.

**Heuristic smells:** No actionable baseline smells. The private callback has an immediate caller requirement and removes duplicated validation; introducing a checked-product abstraction or bundling the existing Backend arguments would add complexity without a demonstrated benefit, consistent with Constitution VI.

Read-only review only. No timing or production-readiness conclusion.

## Spec

No concrete spec violations found in this increment.

The implementation follows contracts/publication-check-reuse.md:3: HeadMoved and guard errors must never invoke publication, and a publication error must leave the cache unapplied. The unchanged complete guard executes first; the callback runs only after `Applied`; the unchanged cache/index application follows `publish()?`. Journal retains the existing mutex, writer lock, cache discard on error, and reopen reconciliation. The `backend_commits` counter remains incremented only after successful publication, matching its previous Journal behavior. Ordinary Memory commits retain their original counter placement.

The callback receives no cache reference, and the exclusive borrow spans validation, publication and application. No public Backend contract, serializer, disk format or acceptance authority changes. Source-body evidence records exact preservation of the production guard and application. New tests cover both formats and callback ordering, rejection, publication failure and complete cache representation.

Keeping the refactor has a concrete architectural purpose: one private owner expresses the complete guard → publication → application protocol and eliminates repeated deterministic validation without issuing a detached reusable capability. This purpose is justified independently of latency improvement.

Known broader requirements remain partial, rather than newly violated. spec.md:87 says a miss remains an open production issue, not a component-only success. Measured baseline p50/p95 are approximately207/231ms; candidate229/259ms. Thus no endpoint gain is demonstrated, the100ms target remains unmet, and separately timed cohorts establish no causal regression. All420 non-timing artifacts and independent no-append restarts match. Likewise FR-004 requires actual-source P1–P8 correspondence; exact body preservation and passing examples do not close native adequacy or P5. The evidence explicitly retains these limitations and makes no production-completion claim.

Standards:0 findings, no worst issue. Spec:0 concrete increment violations; full performance and native-proof requirements remain open.

Primary-agent note: tests-first chronology is separately retained in publication-check-red001 and publication-check-api-red002, with full source versions in publication-check-pilot-001. These reviews supplement the performed checks; they do not replace fresh release reproduction or native mathematical correspondence.

## Standards — evidence and resource controls

No additional findings. The same reviewer inspected publication_check_body.py, publication_check_compare.py, publication_check_retain.py, cleanup114.py, run.py's phase19 selector and test_allocation_phase19.py read-only. Source equality is correctly limited; the comparison binds closed cohorts, distinct binaries, original artifacts and restarts. Retention verifies bytes, hashes, modes and archive payloads. Cleanup qualifies all 422 closed files against the anchored archive and checks ownership, identity and modes before deletion, with a restore ledger. Protected components are filtered before metadata access. Phase19 preserves the original clock and predecessor chain and adds only the declared budget. No checks were reexecuted by the reviewer.

## Spec — evidence and resource controls

No additional concrete findings. The source-body argument is distinguished from full native adequacy (FR-004). Comparison metadata binds the separate source tables, binaries, frozen harness and 128 samples per cohort without claiming a latency gain, causal regression or product SLO. The archive maps 905 files to 462 verified payloads. Qualified cleanup follows FR-013; phase19 preserves original clock and recursive predecessor identities with discriminating controls. Review used bounded metadata and source reads, with no archive expansion, binary rehash, raw restore or disturbance of canonical031. Full P5 and production acceptance remain open.
