# Candidate065 independent review

Skill: mattpocock code-review, /home/kalle/.codex/plugins/cache/mattpocock/mattpocock-skills/1.3.2/skills/engineering/code-review/SKILL.md. Two fresh read-only agents reviewed the seven-file Native working-tree diff against the last published baseline b955dfa5965df05564ac590c200963b10935d341. There are no newer commits; the working-tree diff is used explicitly rather than an empty three-dot HEAD diff. No tests/builds/source writes were delegated.

## Standards

One documented-standard finding: shared_records.rs introduces an unsafe GlobalAlloc implementation. Constitution Technology Constraints requires plan justification and review; the initial065 plan omitted the exception. The plan now records why observing real allocation work requires GlobalAlloc, unchanged System pointer/layout/size forwarding, const nonallocating thread-local Cells, scoped initialization/reset and the bounded current synchronous nonnested closures. Production code remains forbid(unsafe_code).

The follow-up safety review found no concrete allocator defect under the current closed test call graph. Counter increments stay below usize::MAX; measurement TLS remains available during the fixed scopes; destructor-free Cells and outer try_with handle teardown. The justification does not extend to arbitrary/nested closures or a general allocator utility.

One possible smell judgement: the same-owner-or-complete-equality rule appears at three nearby memo branches. This is not a documented-standard violation. We retain the explicit local predicates in this bounded candidate; the source frame and changing-record/float/read-error controls cover the rule. No Native change is made solely for this judgement.

Counts: one documented plan gap, addressed by the recorded exception and safety review; one optional maintainability judgement retained. No other material standards violations were reported.

## Spec

No candidate Spec defects or scope creep found. Strong immutable ownership supports same-object equality; differing owners retain full content equality; an equal-content hit retains the actual fresh read owner. All ten read sites still execute, the default forwards legacy interceptors/errors, and Journal retains with_cache dispatch. Rejected floating-point records cannot establish successful hash entries.

Adoption validation remains incomplete: full canonical and byte-exact endpoint comparisons, independent whole-operation latency measurement and actual-source correspondence remain required. These are expected open obligations rather than a full production-ready claim. All whole P1-P8/Safety remain open.

Counts: zero candidate implementation findings; full production validation remains open.

## Review scope deviation

The Standards agent accidentally ran unscoped git status --short despite the explicit restriction. It reported two excluded untracked names and possible file-metadata access, with no explicit protected content read/hash and no excluded process/path/library access. There is no syscall trace proving whether metadata was touched. No attempt is made to inspect those paths again. The agent made no further tool calls; the safety follow-up used only already-read code. This deviation is retained transparently and is not reported as proof of the protected-access guard.
