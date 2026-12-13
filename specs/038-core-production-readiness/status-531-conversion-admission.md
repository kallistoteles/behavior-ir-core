# Stage 531 — Membership and conversion admission

The trial binds the emitted Rust expression routes for `in`, `wrap`, `rescale`, and `strict_unwrap` to exact admission models. The expression dispatcher forwards the same typed result and diagnostic buffer. A proved acceptance also preserves the operand's registered derived references where the result exposes that operand.

- `in` checks the operand and membership type before decoding any entries. The decoder stops at the first literal refusal and preserves source order and duplicates on success. Its expression identity includes the number and order of the decoded values.
- `wrap` checks that the nominal type exists before reaching its operand. A successful type verdict always supplies exactly one conversion. Converted literals are checked against the target grid and emitted as literals. Other values retain an explicit wrapping expression.
- `rescale` checks the target name and rounding spelling before reaching the operand. The fixed-scale and compatible-source tests follow the operand. The expression identity retains the rounding mode.
- `strict_unwrap` checks migration permission before reaching its operand. It extracts the inner type of an option and reports the exact mismatch for other types.

| Validation | Result |
| --- | --- |
| Source tree | `210406c96dd65aa0efb3cb1447078b61b9b989b7`. The only Rust diff uses the shared diagnostic text helper in the checked conversion branches. |
| Source binding | The main extraction checks 102 reused definitions. A second extraction binds the actual membership decoder and grid wrapper, with explicit literal and grid decisions. |
| Kernel | Twenty-one theorem roots replay in a fresh default Lean kernel. The replay rejects a substituted dispatcher proof. Source controls reject inverted migration permission, bypassed rescale source compatibility, and a dropped membership length. |
| Native | All 46 new IR 0.6/0.8 input cases match the integrated release at both admission entry points. The trial also passes 2,080 previous comparisons, 31 existing targeted tests and all nine tests in the existing migration-admission suite. |

The admission result still depends on reached operand correspondence, the primitive representation laws, and exact individual-literal and grid decisions. Enum mapping, literal decoding, cycle-search completeness, whole-release correspondence and intended deployment qualification remain open. The release acceptance target for the frozen workload remains **p95 ≤ 65 ms** on the intended durable deployment. [Evidence index](evidence/conversion-admission531/archive-index.json) · [Integrated release measurements](status-262-integrated-projection-release-validation.md)
