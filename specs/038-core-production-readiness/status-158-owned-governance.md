# Moving exact content lowers governance candidate cost

Moving strict content into its governance claim lowered the candidate-work median in all three large pairs. The full-transition median went from 57.91 to 54.77 ms at eight starting steps. At 128 starting steps it went from 59.45 to 59.84 ms in the first pair and from 58.83 to 56.03 ms in the reversed pair. Both releases matched the same 1,526 retained files and the correct fresh-process restart response. The repeat matched the same 812 files for the 128-step workload. These are isolated tmpfs measurements.

## What changed

The Store memo receives a closed transition-content value. For shallow strict JSON, Verify hashes that exact value and moves it into the claim. The memo can borrow the claim's content as its original lookup key. It also borrows the claim when charging the existing encoded-input and encoded-output budget. The hit still compares every original input field. Claim validation, the two-entry limit and the 1 MiB eligibility limit remain in the measured path.

Other inputs take the original strict codec. The memo retains their original input as a separate key when construction succeeds. The existing preconditions, canonical hash and claim validation still apply. The Lean model gives both paths the same claim, validation result, lookup key and budget when shallow content materializes without change. [Candidate patch](inputs/resident158/candidate.patch) · [Exact source bindings](evidence/resident158/source-binding.json) · [Model](inputs/resident158/OwnedClaim.lean) · [Independent root and controls](inputs/resident158/OwnedClaimAudit.lean) · [Lean audit](evidence/resident158/model-audit.stdout)

The native controls compare 276 outcomes per release from six fixture reads, with four distinct retained claims. They cover successful current and legacy decisions, edits to every outer field, and accepted and rejected depth cases. The new owned path matches the borrowed result or exact error. The successful shallow claim retains the original string allocation, and the successful fallback retains that allocation in its original memo key. [Native controls](evidence/resident158/controls.json)

## Paired diagnostic

| Starting history | Control p50/p95 (ms) | Candidate p50/p95 (ms) | Candidate work p50 (ms) | Budget check p50 (ms) |
| --- | ---: | ---: | ---: | ---: |
| 8 steps, control first | 57.91/62.95 | 54.77/58.37 | 8.90 → 6.48 | 1.57 → 0.68 |
| 128 steps, candidate first | 59.45/68.23 | 59.84/64.97 | 8.88 → 6.69 | 1.58 → 0.69 |
| 128 steps, control first | 58.83/64.80 | 56.03/61.83 | 8.81 → 6.43 | 1.56 → 0.68 |

Each large cell has one run per release, eight warmups and 128 measured operations. Both releases use the same Stage 157 Core binary and the same phase probes. The candidate builds separately from Verify through the release endpoint. The runner compares the resulting files to the frozen earlier run. The independent recheck compares all eight observations and confirms response recovery in a fresh process without appending history. [Profile](inputs/resident158/profile.json) · [Build bindings](evidence/resident158/build.json.gz) · [Raw run receipt](evidence/resident158/report.json.gz) · [Independent recheck](evidence/resident158/independent.json) · [Repeat profile](inputs/resident158/confirm-profile.json) · [Repeat receipt](evidence/resident158/confirm-report.json.gz) · [Repeat recheck](evidence/resident158/independent-confirm.json)

## Readiness

Stage 157's separate consumer passed 143 cases, and its repository gate passed all 13 checks. The Stage 158 source is on draft PR #41. [Stage 157 CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48432895922) · [Stage 158 CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48436325249) · [Source commit](evidence/resident158/source-commit.json) · [Hosted binding](evidence/resident158/hosted-status.json)

All three large candidate medians exceed the 50 ms target on tmpfs. The prescribed ext4 qualification, whole-source correspondence and complete lifecycle matrix remain open. The production-readiness ledger remains at **15 of 52 tasks complete**. [Readiness ledger](readiness.md)
