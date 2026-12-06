# Narrow shared string byte view (private compiler experiment)

This experiment retains the ordinary compiler boundary in plan.md157/167 and
native-pure-equality.md. It does not establish a verified compiler, general
transmute semantics, or the complete native Core correspondence.

The input is the unchanged160804-byte actual104 IR, SHA256
`1ab84d947a175f5c04313cfffba44f6cdb2fa50d952b8102c9fc3436d7547aa0`.
It includes actual pinned standard-library as_bytes/is_char_boundary bodies.
Their shared-reference transmute is the feature RED in strict104. The original
input is never edited. Synthetic typed-AST mutation controls are separate tests.

The proposed internal primitive has signature `fn<'a>(&'a str) -> &'a [u8]`.
Its premise is an actual valid, initialized, immutable readable Rust string span
whose allocation and borrow remain live. Its physical interpretation preserves
allocation/provenance, starting offset, byte length, bytes and borrow lifetime;
it performs no allocation or write. The returned lifetime is tied to the input.
The premise is not established by equal pointer addresses or a Lean byte list.

The existing Lean Str representation is Slice U8, so the pure data model is
`id`, with no new axiom. The ordinary symbolic call mechanism handles the tied
input/output region rather than introducing an unrelated fresh symbolic ref.
The prototype is copied only after checking the actual unique Structured
as_bytes declaration's safe Rust signature, one shared region, exact types and
absence of other generic/constraint parameters.

Lowering runs after the translator's existing body-region erasure. At this
boundary it requires equal operand/target regions and an exactly equal
destination type. Reverse, mutable, non-u8 and scalar cases remain unsupported;
reserved names in any input function declaration reject before builtin lookup.
The type checks alone are not a proof that erasing arbitrary unsafe-source
lifetime constraints is sound. In particular this experiment is not authority
for translating arbitrary unsafe lifetime-extending transmutes. Its admitted
source is the exact pinned104 input, not a user-selected replacement body.

The physical primitive interpretation and actual caller readability/borrow
premises still require explicit source correspondence. Successful extraction,
typed controls or compilation of emitted Lean must not be reported as closing
those obligations. All23 other opaque dependencies and complete Core P1-P8,
observations, storage, lifecycle/performance and independent release remain.

Test history is retained explicitly: original controls were frozen before the
candidate; a later import fix and review-driven lifetime/destination controls
have their own versions. The original strict104 translation failure is the
observed string-view feature RED. The later007 result and new metadata
controls are distinguished below.

Actual007 now builds the private compiler and passes25 typed controls. Strict
translation reaches a separate explicit metadata read in is_char_boundary and
rejects PtrMetadata on shared &[u8] at str/mod.rs156:8-29. It globally aborts
without emitted files; neither Lean nor Native acceptance follows.

The next candidate lowers only an explicit non-retagging Copy/Read of that
shared byte-slice metadata into `fn<'a>(&'a [u8]) -> usize`, using the existing
Lean Slice.len model. The actual valid/readable/live span premise establishes
that its length is the carried byte length and fits usize. It allocates/writes
nothing and returns no reference. Raw pointers, mutable references, other
element types, other metadata results and retagging operations remain outside
this lowering. Metadata arguments inside Ref construction remain handled by
the existing translator. Exactly two synthetic primitives and one explicit
metadata-read replacement are expected for the unchanged104 input.

The length signature uses the checked as_bytes region parameter and output
byte-reference type as its input prototype. It is an internal primitive,
not an invented extracted Rust function. Each replacement retains the original
operation span. New length controls and their annotation-only amendment are
retained before the first attempted build of this extension.
