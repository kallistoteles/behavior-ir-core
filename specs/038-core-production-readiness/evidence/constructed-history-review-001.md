# Read-only review of constructed history hash reuse

Fixed point: `4cf5bd16350f9c28b1c3e01dd83cc9f9c25837fb`. Two fresh-context read-only agents explicitly required by applied code-review skill; uncommitted WIP diff used since three-dot HEAD would omit changes. No later commits at review time. Source two files only; prospective pilot/contract as local spec. Agents completed.

## Standards

No findings on the Standards axis.

store.rs:2843: Routing the constructed event through the existing memo preserves the execution-equivalence and semantic-authority requirements in ARCHITECTURE.md:95–124 and .specify/memory/constitution.md:80–109. The memo stores only successful hashes, compares the complete TransitionRecord, and retains its two-entry bound. Prepublication insertion establishes no acceptance authority. Fresh backend reads, error propagation, position/parent/head checks, and mutable-backend invalidation remain intact.

history_identity_reuse.rs:174: The added test checks complete independent expected identities, fresh head/record reads, and avoided hashing for both history formats over three positions. This supports Constitution III and IV; reported red/green execution supplies tests-first evidence. Reviewer did not run tests.

No actionable baseline smells. Explicit two-format fixture setup is reasonable for this focused test; the production change introduces no new abstraction, cache or unrelated responsibility. Scoped WIP review only; no latency or production-readiness conclusion.

## Spec

No spec findings in this increment.

Missing or partial requirements: none identified in the two-file change. The new test covers both formats, three fresh post-commit positions, complete expected HistoryRef equality and fresh head/current/parent reads, matching contract line3. Full validation and endpoint comparison remain explicitly pending in checkpoint037:5. Whole native/P1–P8, release readiness and performance acceptance remain broader open requirements.

Scope creep: none. The sole production change routes the initial action-record digest through the existing two-entry memo, as permitted by contract line5. No cache, API, persisted format or trust change was added.

Incorrect implementation: none identified. store.rs:2845 retains a complete immutable record only after successful record.hash(). Failed hashes never enter the memo (221–228); canonical hashing rejects floats, preserving signed-zero controls. Every history query still acquires actual backend records, compares complete records, and performs position/parent/captured-head checks (271–315). Mutable backend access still clears the memo (1230). A provisional digest changes neither publication nor authority: child authority is carried only after Applied (2876–2877), and retry reconstructs identity from actual stored history (2453–2502). This satisfies the contract: a memo entry computed before publication is only a pure value and grants no acceptance or continuation authority.

Read-only review; no builds or tests run.

Native-change summary: Standards zero findings; Spec zero findings. Broader production obligations remain open.

## Standards — retained controls

Additional Standards review: 0 hard violations; 1 possible nonblocking smell.

Possible Duplicated Code: constructed_history_prepare_base.py:15, constructed_history_compare.py:13, constructed_history_retain.py:12, cleanup115.py:20 and commit_syscall_diagnosis.py:17 repeat the strict closure predicate requiring exit0, no stop reason, empty tree/group, no killed leftovers and unchanged sources. A shared strict helper could prevent drift. This is a baseline heuristic, not a documented-standard violation or current blocker.

No further findings in the six controllers or two plans. Explicit source/build identities and diagnostic scope match Constitution IV,V,VII and docs/production.md:13,64. Cleanup verifies retained archive, exact file bytes/modes, closure receipts and restore mapping before deleting the specified historical roots. Comparison preserves separate cohorts, distinct binaries, complete non-timing equality and independent no-append recovery. Untracked additions were read in full and bounded result metadata inspected. No controllers/builds/tests/binary hashing/archive expansion executed. Actual master/final canonical and broader product requirements remain open.

## Spec — retained controls

No additional Spec-axis findings.

Within this increment the manifest records matching complete harness/lock/build-subject identities, distinct binaries,420 identical non-timing originals and both exact no-append restarts (pilot line19). Baseline explicitly retains published036 build/source provenance without claiming a fresh compilation (line17). Cleanup115 confines deletion to the two declared closed roots and maps all844 files and directory/file modes to retained archive restoration (line21,FR013). Source-frame controller requires the complete Store source to differ by exactly the authorized call/comments. Quantiles218/241ms to190/223ms remain observations without causal/SLO inference (line20). Whole-cohort tracer costs are not attributed to individual commits. No scope creep or incorrect implementation identified.

Complete source correspondence, externalSafety, full original-eight, final canonical/master, performance acceptance and release completion remain explicitly open; no extra defect in this bounded increment. Source and bounded JSON review only, no execution, binaries, archive expansion or workspace mutations.

## Disposition of the control heuristic

keep the current explicit closure checks in these frozen independently retained controllers. The repeated predicate is small and identical; this nonblocking heuristic does not justify rewriting already executed evidence controllers. Reconsider a shared helper when the closure protocol changes, with discriminating controls. Current production code adds no abstraction/cache.

Overall Standards: zero hard violations, one possible nonblocking duplication smell. Spec: zero findings within this increment. Native correspondence and whole production acceptance remain open.
