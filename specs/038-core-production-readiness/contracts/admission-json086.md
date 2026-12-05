# Candidate086 admission JSON correspondence — open

The production-readiness contract is unchanged. This private candidate replaces admission's call to `serde_json::to_value(&WModule)` with direct construction of the complete same JSON value. It still materializes that complete value and invokes the original `checked_wire_lengths` with the original error mapping. Public `Serialize` code is untouched, including serializers other than JSON. This is a source-extraction candidate, with no transition-latency claim.

The required equation quantifies every valid, finite Rust `WModule` value, including malformed builder inputs: the original JSON serializer and candidate constructor return equal complete `Value`s, or the same first serialization error under the applicable error observation. Admission observes that error's display string and maps it to the same `ENCODING_LIMIT` result. A stronger internal error projection may include category, line and column. Allocation, valid-reference, stack, compiler and actual dependency/cfg premises must be stated when instantiated; they cannot be silently assumed proved.

The intended structural argument is:

1. Retained leaf types use the unchanged serde JSON encoder on equal full inputs. Their metadata, options, numbers and container contents are preserved; no simplified callback supplies a desired answer.
2. Induction over the finite wire-expression tree relates all12 expression constructors and the enclosing expression. Externally tagged enum names, newtype versus struct representation, every field and recursive child are explicit. Source locations remain represented.
3. Ordered list lifting preserves element order, duplicate multiplicity and the first child error. Payload maps retain every String key in the original BTreeMap iteration order. Lifecycle field pairs remain tuple arrays, including duplicate names. Optional expressions retain null/some behavior.
4. The eleven composite struct workers destructure every source field without `..`; their JSON fields follow original declaration order. Module sections, conditions/effects, lifecycle/commands and both read-body forms compose the child relations. The source schema check and compiler exhaustiveness help detect omissions but are not proofs of this induction.
5. Equal complete JSON inputs to the unchanged length checker imply identical checked paths and first length error. This uses congruence of the actual unchanged function, rather than a replacement checker or a smaller projection. The original semantic-profile precheck and error mapping remain exact.

These are proof obligations and a proposed decomposition, not checked Lean roots or established Rust/serde/container correspondence. Finite comparison with the unchanged public serializer is a discriminating native control. It does not prove the universal equation, full admission, P1–P8, or production readiness.

The direct array workers are intentional repetition: recursive callbacks/dictionaries would recreate the mixed declaration problem that prevents extraction. Each stops at its first error and returns after the loop, preserving the existing backend-compatible control shape. This avoids changing public generic serialization or introducing a new dependency. Reconsider the repetition if the supported extraction model later admits a simpler equivalent traversal.

The next full-root diagnostic prospectively reserves96MiB cache growth and permits600 seconds for Aeneas, because passing the former signature barrier may expose translation work never reached by085. The original2400-second worker,3600-second attempt, one CPU, address/file/storage/free-space limits, genuine preset and source/body checks remain unchanged. A timeout or failed translation remains failed evidence.
