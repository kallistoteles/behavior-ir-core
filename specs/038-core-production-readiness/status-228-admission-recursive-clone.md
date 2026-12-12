# Stage 228 — Recursive expression cloning in admission

Replacing the derived `Clone` bodies for six expression types with direct recursive workers removes two of the three mixed recursion groups from the complete admission translation. The formatted variant is Git tree `37c22ae0a0583568b6c5cc0d504e03369ece47b0`. Its public `Clone` implementations delegate to workers that preserve constructor choice, field order, hashes and source metadata. [Two-file patch against Stage 227](evidence/admission-recursive-clone228/clone-workers.patch) · [Cumulative patch against the release candidate](evidence/admission-recursive-clone228/variant.patch) · [Audit](evidence/admission-recursive-clone228/audit.json)

| Check | Result |
| --- | --- |
| Complete strict `admit_wire` extraction | 676 structured local bodies and 18 exact source files |
| Complete strict Lean translation | One reported mixed group, for the recursive Wire Serde serializer. Exit 2 with zero generated files |
| Original admission results | 202 fixtures and 512 three-vertex dependency graphs match across both public input paths |
| Focused Rust suites | 60 passes |
| Direct native cloning | All 24 semantic expression variants, three query variants and all 12 Wire expression forms checked across both binaries |

The direct native probe checks 2,033 semantic expression visits and 162 query visits per binary, including three admitted migrations. It compares constructor payloads, ordering, hashes and source locations. The source audit compares the field origins in the six actual Rust compiler expansions with the direct workers. It detects a substitution of one same-typed string field for another. Named library operations and recursive worker calls retain their own refinement obligations. [Reproduction inputs](evidence/admission-recursive-clone228/archive-index.json)

## Remaining formal obligations

A focused extraction acquires the exact `clone_expr` and `clone_wexpr` worker roots. Aeneas reaches its trait-call simplification pass, which fails while processing the derived `Clone` for option-bearing `Type` and `WType`. The two roots still need translation and checked correspondence.

A separate small recursive `Clone` probe checks the alternative extraction mode. The strict preset exposes the same mixed function and trait grouping. Charon produces a monomorphized graph with a different configuration, and the pinned Aeneas executable rejects that configuration at its preset check. The production variant retains the normal strict extraction settings. The evidence includes both configuration attempts and the two initial synthetic-fixture refusals.

The complete admission proof remains open. The whole-root Serde group and the focused type-clone failures are distinct observed translation boundaries. [Prior control-flow stage](status-227-admission-control-flow.md) · [Release candidate assessment](status-225-current-candidate-acceptance.md)
