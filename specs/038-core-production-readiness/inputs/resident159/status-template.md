# Retaining the exact admitted module rendering

RESULT

## What changed

Each admitted module starts with an empty memo. The first call to the existing wire encoder retains its complete result for the life of that module. Later callers receive the same owned string as before. Clones made after rendering share the retained bytes. The encoder includes source metadata, so two modules with the same behavior hash may still have different retained bytes. All existing full wire comparisons use the same rendered representation. [Candidate patch](inputs/resident159/candidate.patch) · [Exact source bindings](evidence/resident159/source-binding.json)

Separate native builds match the complete wire bytes for seven admitted fixtures over all five accepted versions, 0.4 through 0.8. Each fixture includes a changed source location with the same behavior hash and a different exact rendering. Eight threads simultaneously read each cold module twice. The candidate performed one actual render for the sixteen requests. The rendered result also survives cold and warm cloning and a caller mutating its owned copy. [Native controls](evidence/resident159/controls.json)

Lean proves that each modeled call, starting from an empty or exact memo, returns the original encoder result and preserves the exact memo. It also checks that a behavior-equivalent program with changed metadata cannot use the original memo. The proof assumes the admitted program stays immutable and uses the existing encoder as a deterministic function. [Model](inputs/resident159/WireMemo.lean) · [Independent root and controls](inputs/resident159/WireMemoAudit.lean) · [Lean audit](evidence/resident159/model-audit.stdout)

## Paired diagnostic

TABLE

Both releases use the same workloads and retained original products. Each large pair uses eight warmups and 128 measured operations per arm. The instrumented candidate counts the module encoder requests and the actual renders within the timed native operation. The independent recheck verifies the original observations, response identities and fresh-process recovery without an append. [Profile](inputs/resident159/profile.json) · [Build bindings](evidence/resident159/build.json.gz) · [Raw run receipt](evidence/resident159/report.json.gz) · [Independent recheck](evidence/resident159/independent.json)

## Readiness

HOSTED

SCOPE
