# Stage 230 — Ordered lookups in current admission

The private tree `2eb1f989359498fdf555015576b917a7ee514257` applies the ordered-lookup and callback approach from [087](checkpoint-087.md) and [089](checkpoint-089.md) to the current [generated projection candidate](status-229-generated-admission-projection.md). Eight direct lookups used in the earlier whole-root experiment are expressed as first-match loops. Three parameter lookups share a single helper. The source preserves field iteration order, borrowed matches, zipped source positions and the declaration-location fallback. The five callback adapters continue calling the same functions on the same inputs. [Patch from Stage 229](evidence/admission-ordered-lookups230/lookup-only.patch) · [Cumulative patch](evidence/admission-ordered-lookups230/variant.patch)

| Check | Result |
| --- | --- |
| Complete text and wire admissions | 202 fixtures match the original output, with 97 accepted and 105 refused |
| Exhaustive three-vertex dependency graphs | All 512 complete original results agree and the independent order/cycle oracle passes |
| Unchanged focused Rust suites | 84 passes across 13 suites |
| Compiled lookup mutation | Reversing the name comparison changes 134 complete original outcomes |
| Strict whole `admit_wire` extraction | 679 Structured local bodies across 18 source files |
| Concrete slice iterator `find` declarations | 2 in the parent and 0 in this variant |
| Strict whole Lean translation | 1230 prepasses, exit 2, 0 generated files |

Aeneas reaches the `str::trim_end_matches` signature used in exact-number formatting at `crates/behavior-core/src/exact.rs:267`. It reports that signature as unsupported. The earlier admission tree had the same diagnostic in [Stage 089](checkpoint-089.md), with an ASCII-zero adaptation recorded in Stage 090.

The staging guard initially rejected an edit matching multiple decimal constructor calls. Restricting the edit to `from_str_exact` left the arithmetic call sites intact. Both exact patches reconstruct the tested tree from their respective parents.

The current runtime and production benchmarks are the guarded Journal release candidate. This experiment supplies a source-bound translation diagnostic and finite native comparisons. The complete Rust–Lean admission relation and supported physical deployment qualification remain open. [Audit](evidence/admission-ordered-lookups230/audit.json) · [Reproduction archive](evidence/admission-ordered-lookups230/archive-index.json) · [Candidate disposition](status-225-current-candidate-acceptance.md)
