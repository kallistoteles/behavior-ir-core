# Stage 265 — Derived equality and coercion on the integrated candidate

Strict acquisition rooted at `semantic::types::coerce` succeeds on the same Rust commit used for packaging and runtime validation, `ae316a7ae4d1e1a6d19cdbce369498aabdff9095`. It emits the compiler-derived `PartialEq` implementation for `Type`, including its discriminant guard, recursive Option comparison, and payload comparisons. [Audit](evidence/integrated-coercion265/audit.json) · [Raw emission and kernel receipts](evidence/integrated-coercion265/archive-index.json)

Two checked laws establish structural equality and coercion for every input in the emitted operand representation. Different variants compare unequal. Options compare their payloads recursively. Equal types use `Keep`, an integer may convert to decimal, and an exact payload-type match may be wrapped in an Option. Comparison of enum, nominal and exact-unit payloads uses their emitted methods and the existing value-level String, Option and Arc models.

The generated Rust `Type::Bool` name shadowed Lean's `Bool` in one result annotation. The compilation copy qualifies that annotation as `_root_.Bool`. All emitted expressions and the Rust source bytes are preserved. A fresh default kernel checked both roots and their 4,138-declaration closure. The independent recheck rejected a substituted theorem term, and the same structural derivation rejected an emitted mutation that made distinct variants compare equal.

This establishes the two laws under the stated models. Native adequacy of the external models, public operator typing, whole admission, and the other P1–P8 obligations remain open. [Production-readiness ledger](readiness.md)
