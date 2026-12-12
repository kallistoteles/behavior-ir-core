# Stage 348 — Boolean admission proof and whole-module translation

The directly emitted Rust-to-Lean `finish_operator` admits `And` and `Or` exactly when there are at least two operands and all operand types are Boolean, under the listed iterator, type clone, nominal read, and location clone premises. Both conversion loops keep every operand in order. The composition calls the original expression constructor on success and the original type diagnostic on refusal, using the ordered type slice and the original error-state update. The theorem characterizes the operator completion branch after child expressions have been typed. The direct export still models `Ctx::type_error` as external. [Direct constructor export and its boundary](status-343-generated-core-reference-proof.md)

A fresh default Lean kernel accepted four roots and their 6,593 declaration dependencies. The replay uses the prior source-bound external axiom allowlist. It rejects a substituted theorem proof. Lean also rejects the model when only the expected refusal code changes from `TypeMismatch` to `OpNotAllowed`. The archive contains the exact generated function file, proofs, command receipts, allowlist, and both negative controls.

## Whole-module and lifecycle translation

| Source experiment | Native comparison | Translator result |
| --- | --- | --- |
| 344, explicit candidate traversal, effect target field lookup, and display handling | All 760 complete outputs are byte-identical across separately built binaries, covering 46 candidate cases, 202 module cases, and 512 dependency graph cases | 16 primary diagnostics, down from 17 on the previous tree. The `effect_target` closure diagnostic disappears. `pretty::text_in` changes from `Unexpected` to `Unreachable`. |
| 345, creation diagnostics and value ordering | The same 150 lifecycle outputs, including ordered missing-field diagnostics. All 11 existing creation, removal, and pretty tests pass. | Scoped lifecycle export reports unsupported nested borrows during field validation and the display diagnostic. |
| 347, isolated creation field helper | The same 150 lifecycle outputs and all 11 existing tests pass again. | The nested borrow diagnostic follows validation into `creation_field_values`. Restoring the original display implementation restores its `Unexpected` diagnostic. |

The scoped lifecycle runs use the same explicit opacity for `Ctx::expr` and keep normal typechecking, normalization, and borrow checking. None of the three admission experiments emits a complete Lean module. The 347 experiment does not establish a proof for entity creation. These source patches remain experiments.

The patched Charon pipeline can build the converter and produce the observed intermediate files. The full upstream `make test` ended during the OCaml build because the environment lacks `visitors.ppx` and `ppx_deriving_hash`. That gate remains open. The next whole-module translation work must address the borrow representation itself or restructure the inputs to avoid that representation before translating the relevant code.

The resident performance criterion remains p95 ≤ 65 ms per frozen cell. Stage 262 qualifies all five cohorts on the ext4 guest. Whole-source correspondence and qualification of the intended physical deployment remain open. [Readiness ledger](readiness.md) · [Guest release measurements](status-262-integrated-projection-release-validation.md) · [Evidence and verifier](evidence/boolean-admission348/)
