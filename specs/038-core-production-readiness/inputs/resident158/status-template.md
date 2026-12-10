# Moving exact content lowers governance candidate cost

RESULT

## What changed

The Store memo receives a closed transition-content value. For shallow strict JSON, Verify hashes that exact value and moves it into the claim. The memo can borrow the claim's content as its original lookup key. It also borrows the claim when charging the existing encoded-input and encoded-output budget. The hit still compares every original input field. Claim validation, the two-entry limit and the 1 MiB eligibility limit remain in the measured path.

Other inputs take the original strict codec. The memo retains their original input as a separate key when construction succeeds. The existing preconditions, canonical hash and claim validation still apply. The Lean model gives both paths the same claim, validation result, lookup key and budget when shallow content materializes without change. [Candidate patch](inputs/resident158/candidate.patch) · [Exact source bindings](evidence/resident158/source-binding.json) · [Model](inputs/resident158/OwnedClaim.lean) · [Independent root and controls](inputs/resident158/OwnedClaimAudit.lean) · [Lean audit](evidence/resident158/model-audit.stdout)

The native controls compare 276 outcomes per release from six fixture reads, with four distinct retained claims. They cover successful current and legacy decisions, edits to every outer field, and accepted and rejected depth cases. The new owned path matches the borrowed result or exact error. The successful shallow claim retains the original string allocation, and the successful fallback retains that allocation in its original memo key. [Native controls](evidence/resident158/controls.json)

## Paired diagnostic

TABLE

Each large cell has one run per release, eight warmups and 128 measured operations. Both releases use the same Stage 157 Core binary and the same phase probes. The candidate builds separately from Verify through the release endpoint. The runner compares the resulting files to the frozen earlier run. The independent recheck compares all eight observations and confirms response recovery in a fresh process without appending history. [Profile](inputs/resident158/profile.json) · [Build bindings](evidence/resident158/build.json.gz) · [Raw run receipt](evidence/resident158/report.json.gz) · [Independent recheck](evidence/resident158/independent.json)

## Readiness

HOSTED

SCOPE
