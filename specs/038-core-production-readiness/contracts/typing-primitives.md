# Typing extraction primitive boundary — candidate, not admitted

The existing whole-Core correspondence contract permits justified source-bound generic primitives. This dossier identifies the concrete candidate; it does not yet admit its native/library relation. The independent51-root Core038 model retains its earlier scope. No new native theorem follows from elaboration.

Producer: typing-candidate-extract009, pinned Charon0.1.315/Aeneas nightly-2026.11.15-1dc8ad3, Rust1.100.0-nightly analysis versus1.98.1 native. All three decision roots and their recorded preset/default library closure remain. No extra opaque/exclude rule or desired-result callback was introduced. Split generation leaves Core Types/Funs unchanged; only the deliberately separate external templates receive the handwritten models in model/TypingPrimitives/.

| Reached external API | Defined model | Owning analysis source / outstanding justification |
|---|---|---|
| Option equality | Compare constructors; invoke the supplied element comparison only for two present values. | core/src/option.rs:2441; preserve comparator order, failure and exact instances. |
| Option Try::branch | Present → Continue; absent → Break(None). | core/src/option.rs:2875; bind the actual residual and Never representations. |
| Option FromResidual | None → None; eliminate impossible Never. | core/src/option.rs:2889; no arbitrary residual success. |
| Box inequality | Invoke the element inequality. | alloc/src/boxed.rs:2185; borrowed contents, comparator effects and allocation representation. |
| String equality/clone | Exact Lean String equality; clone preserves the complete string. | alloc/src/string.rs:350/2425; UTF-8 value equality and copy, native/analysis source binding, allocation/abort effects. No case folding or normalization. |
| Arc clone/deref | Preserve/retrieve the complete immutable payload. | alloc/src/sync.rs:2521/2570; shared ownership/refcount validity, Global allocator, borrowing and operational resource premises. |
| Arc equality/inequality | Invoke the payload comparison on complete declarations. | alloc/src/sync.rs:3745/3766; actual pointer shortcut is equivalent only with the reached lawful, pure structural Eq instances. No claim for arbitrary effectful or non-reflexive PartialEq clients. |

The source paths above belong to the pinned analysis sysroot at w001/analysis-toolchain/a0039/sysroot/lib/rustlib/src/rust/library. Full file hashes/ranges are retained in the result index. They establish the inspected implementation, not equality to the separate native stdlib. That compiler/library/cfg bridge remains open.

Arc is represented as a structure containing its value. The reached payloads are complete NominalInfo/EnumInfo declarations with no interior mutability. Its model does not expose pointer identity, refcounts, allocator state or arbitrary mutable user objects. Native Arc cloning can abort beyond its reference-count limit; String/Box/Vec allocation and recursion can also fail operationally. These effects must be handled by justified runtime premises and complete operation outcomes before native acceptance. They cannot silently become guaranteed model success or a smaller admitted semantic input domain.

MaybeUninit remains an explicit dependency type with uninitialized/initialized constructors. No read/write/assume-init API or native representation law is admitted by that definition. Existing Aeneas scalar, slice, vector, array, result and clone models likewise require their actual reached operation/instance and observation adequacy to be bound. Importing the whole library is not a blanket admission.

Metadata equality is complete structural equality. Equal declaration digests do not authorize replacing comparison of names, ordered enum members, underlying kind, scale or operation mask. The independent model's four permission booleans require an admission/representation invariant when related to a native u8 mask; raw public API values with upper bits or invalid scales cannot simply be identified with admitted declarations. The finite corpus deliberately exercises some of those raw values.

Required next closures: freeze the reached compiled source/cfg/library instances; justify each generic model at those observations/effects; establish independent typing rules and actual generated-body refinement; check exact expected theorem types/transitive axioms with fresh kernel replay; reject wrong fields/errors/source/dependencies while allowing benign changes. Then prove the candidate refactor agrees with the original complete semantics or replace the production owner under a completed source proof. Finite tests and clean elaboration are supporting evidence throughout.

Checkpoint015 establishes complete logical structural equality for the extracted raw Type/Unit/NominalInfo/EnumInfo carriers and exact extracted coercion. This includes lawful reflexivity for those defined immutable payload models, rather than an assumed application comparison. Actual wrong-conversion and omitted-scale Rust controls reject after complete extraction/elaboration. Source-chain validation includes the complete43-file inventory. The independent type representation, native pointer/allocator/string/container adequacy and compiler/cfg bridge above remain unadmitted; no blanket stdlib trust follows.

Checkpoint016 proves the complete data-level carrier/model relation, its exact recursive four-bit representation domain and existence, output decoder injectivity, full equality/type-check/coercion correspondence and actual named permission-bit meanings. All32 hash bytes and optional scale values are preserved; scale admission and native heap/allocator/library/cfg adequacy remain separate. A changed actual Rust ORDER constant is a compiled/extracted semantic rejection, while benign Rust source rechecks. This narrows the remaining mathematical data gap but does not admit the native/library boundary or whole-Core execution.

Checkpoint017 establishes logical unit/type clone identity and exact primitive construction, numeric classification/conversions, scaling and ordered promotion for the source-bound private candidate. These reduce operator-proof dependencies but do not admit native allocation/refcount/abort behavior or the production-derived-versus-private-explicit Type clone bridge. The new20-root check retains all earlier representation laws; complete operator cases and native/library/compiler/cfg closure remain required.

## Operand and unary branch progress — checkpoint018

Twelve new roots prove exact one/two/other arity and raw/represented/composed Not, option-presence and Some branch results, preserving complete types, conversion order and exact errors. An actual compiled/extracted wrong-arity Rust control fails one_operand_exact. The combined32 roots pass fresh checking; full public exact_op pre-dispatch and other operators remain open. No P1–P8 closure follows. See ../checkpoint-018.md and ../evidence/typing-operands-001.json.

## Complete candidate unary pre-dispatch — checkpoint019

Five roots prove generic bounded scanning and complete candidate public type_of_op results for Not, IsNone, IsSome and Some under the full declared representation. Some Exact returns LossyConversion before the branch helper; raw helper behavior alone is insufficient. Actual source mutation, exact-type/axiom controls, benign changed source and40 expected native scenarios discriminate this boundary. Other operators, native/refactor/library adequacy and P1–P8 remain open. See ../checkpoint-019.md.

## Actual native source intake — checkpoint022

The exact source/library/cfg bridge is now inventoried against the actual native compiler's reported commit. Eight of ten selected source ranges are byte-identical; all five full files differ. Native Option<Infallible> versus analysis Option<!>, Arc allocator traits and operational refcount/abort, derived String/Vec/slice dependencies, lawful pure payload comparisons, valid heap representation and the original/private clone bridge still require justification. Actual reached Core types pass49,173 finite native clone/projection checks and36 metadata distinctions. Native arbitrary/effectful Eq counterexamples enforce the model's stated domain. The oversized whole-crate MIR attempt remains rejected, not proof. See [checkpoint022](../checkpoint-022.md) and [complete retained source/probe/control index](../evidence/native-typing-boundary-001.json). No new formal root or P1–P8 admission follows; explicit ordinary compiler assumptions remain allowed by the existing contract.

## Common nominal selector — checkpoint023

Three fresh-checked roots cover all raw selector cases, complete represented metadata and actual-helper/model composition. The original native nominal_pair function bytes equal the private candidate's bytes. Actual scale-omission source rejects before downstream use; wrong selector/type/axiom controls discriminate, and benign changed Rust rechecks. These laws retain the unadmitted native Arc/string/vector/heap/resource and compiler/cfg boundaries above. They do not establish full ordering/public comparison dispatch or close P1–P8. See [checkpoint023](../checkpoint-023.md).
