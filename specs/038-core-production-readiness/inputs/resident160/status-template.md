# Reusing governance encoding and validation inputs

RESULT

## What changed

The candidate uses the exact byte count already produced by the content hash operation. For a strict shallow claim, replacing the encoded null placeholder with the encoded content gives the complete claim length. Store still charges both the content and the claim against the same 1 MiB memo limit. The strict-codec fallback or absence of an exact count still takes the existing streaming budget check. The memo still compares the complete original input on a hit. [Candidate patch](inputs/resident160/candidate.patch) · [Exact source bindings](evidence/resident160/source-binding.json)

Governance validation now passes a borrowed decision to Core. Both the owned and borrowed paths call the same typed decision validator. The borrowed path retains the strict codec fallback and its errors. Live evaluation, policy authorization and commitment still run under the existing checks. [Native controls](evidence/resident160/controls.json)

Each release ran 100 governance cases and 312 decision cases based on four retained claims. The controls compare identities, full-claim hashes, encoded charges and exact errors. The production budget predicate admitted 1,048,574 and 1,048,576 bytes and refused 1,048,578. Tests also cover UTF-8 and escapes, deep accepted and rejected claims, malformed hash fields, and successful and rejected 0.7 and 0.8 decisions. Lean checks the length substitution and the borrowed validator's result and error projection under their stated premises. [Model](inputs/resident160/ExactCharge.lean) · [Audit roots and controls](inputs/resident160/ExactChargeAudit.lean) · [Lean audit](evidence/resident160/model-audit.stdout)

## Paired diagnostic

TABLE

Both releases use the same workloads and retained original products. Each large pair uses eight warmups and 128 measured operations per arm. The instrumented candidate counts the production size-reuse branch and the earlier wire memo calls. The independent recheck verifies the original observations, response identities and fresh-process recovery without an append. [Profile](inputs/resident160/profile.json) · [Build bindings](evidence/resident160/build.json.gz) · [Raw run receipt](evidence/resident160/report.json.gz) · [Independent recheck](evidence/resident160/independent.json)

## Readiness

HOSTED

SCOPE
