# Stage 229 — Generated admission JSON projection

The tested variant at Git tree `7e0b6c4884c254cd7a45248d8977b1b6fbaf0b84` generates its recursive JSON projection from the existing Wire declarations. The experiment keeps the existing public Serde implementation available, calls it on leaf values and retains the actual length guard and error mapping. The generator expands 14 recursive record or enum declarations through 29 functions. It rejects unsupported serialization attributes instead of guessing at their meaning. [Generator](./evidence/admission-generated-projection229/generate.py) · [Patch against Stage 228](./evidence/admission-generated-projection229/projection-only.patch) · [Cumulative patch](./evidence/admission-generated-projection229/variant.patch)

| Check | Result |
| --- | --- |
| Direct native comparison | Exact complete values and JSON bytes for 162 decoded corpus inputs, plus synthetic constructor and metadata cases |
| Compiled projection mutation | Omitting an expression's source location fails the original JSON comparison |
| Compiler-expanded schema audit | All 14 generated declarations match the actual Serde derivation's fields, field origins and constructor tags |
| Original end-to-end admission | 202 fixtures and 512 three-vertex dependency graphs reproduce the exact results |
| Focused unchanged Rust suites | 60 passes |
| Full strict `admit_wire` extraction | 694 structured local bodies and 18 exact source files |
| Strict Lean translation | Exit 2, 0 generated files and 0 reported mixed recursion groups versus 1 on Stage 228 |

Aeneas stops at the signature of the standard slice iterator's `find` method. The translator cannot represent a constraint relating a higher-ranked lifetime to a free lifetime. The audit records the instantiated signature.

The generator uses the existing declarations as the single source for the field layout. Source inspection compares that layout to the actual compiler expansion of the public Serde implementation. Lean checks the generic ordered sequence and named-field laws, including preservation of the first error. A negative Lean control suppressing that error fails. The complete native serializer relation, recursive representation and admission proof remain open. [Audit and retained limits](evidence/admission-generated-projection229/audit.json) · [Reproduction archive](evidence/admission-generated-projection229/archive-index.json)

The earliest setup check rejected a Serde attribute on an unrelated decoder type. The generator now scopes that check to the Wire declarations it parses and still rejects a changed attribute on a projected declaration. The native mutation and its failed comparison are retained. The complete compiler IR stays hash-pinned in the owned data workspace. [Candidate release disposition](status-225-current-candidate-acceptance.md)
