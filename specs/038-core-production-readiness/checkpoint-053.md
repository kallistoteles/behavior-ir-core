# Checkpoint053 — independent type resolution and declaration premises

**Ten universal type-resolution laws pass fresh selected-root checking, and all460 actual CLI cases match their independently expected results. This implements the type-resolution stage of the admission model; it does not complete program admission, native correspondence or production readiness. No runtime source changes.** The full goal and15/37 closed task count remain unchanged.

## Mathematical result

`Core038.TypeResolution` defines all eleven wire-type forms and a concrete resolver against supplied enum, nominal and entity registries. A separate inductive relation specifies successful resolution without calling that resolver. Exactness is proved in both directions for every wire type and registry, and the relation is functional.

The model retains complete enum/nominal descriptors, including ordered members, underlying primitive, permissions, scale and32-byte digest. `RegistrySound` explicitly requires lookup-name agreement and necessary descriptor validity. Under those premises, successful resolution yields a declared type, and declared types are well formed. The malformed Boolean-based scaled nominal from052 cannot satisfy the declared-type relation.

Other universal laws preserve an inner failure through an option, keep the same resolved value type for `Id` and `Ref`, reject nondecimal exact nominals, preserve the complete nominal descriptor, and report an unknown enum before an outer nested-option error. Errors contain concrete code/message/location values, with the native display spelling used in the diagnostic model.

Both ordinary and benign changed source pass independent expected-type/axiom audit and fresh literal-kernel replay over920 selected transitive declarations, with invalid-proof rejection. The checker explicitly reports that not every imported constant is rechecked. [The result index](evidence/type-resolution-001.json) binds all ten independently expected roots and actual run evidence.

Four effective semantic controls reject accepting an unknown reference target, deleting nominal scale metadata, accepting a nondecimal exact nominal, and reporting the outer option error before an inner unknown-type error. Each is located at an actual failed semantic theorem. Additional unused-simp diagnostics are recorded separately. A weakened theorem and injected transitive axiom both compile to their independent audit stage and are rejected there.

## Native comparison

The unchanged quality017 CLI processes23 base types at option depths0–3 under each of IR0.4–0.8:460 cases. The matrix checks complete rejected AdmissionResults, messages, locations, error order and exit codes. There are113 accepted cases,314 resolution failures,25 subsequent stored-field restrictions and8 IR0.4 reference-version rejections. Accepted declaration/program hashes are observed rather than independently derived.

The cases retain arbitrary enum member strings, including an empty string and a Unicode member, without imposing identifier grammar on enum values. The stored-field comparison follows the actual current admitted surface, including an optional entity type. These are compatibility observations, not a new scalar-field policy.

Eight `Id`/`Ref` pairs under IR0.5–0.8 have distinct entity-declaration and program hashes despite resolving to the same value type. **The eventual admission representation must retain the original reference metadata alongside resolved types.** IR0.4 rejects `Ref` before resolution and is deliberately excluded from those pairs. Use-site field restrictions and wire-version gates are not falsely reported as failures of the standalone resolver model.

The native comparison is finite conformance evidence. It does not establish a general theorem about the Rust `resolve_type` implementation, accepted hash derivation, or complete observations. Actual source correspondence remains required.

## Retention and validation

[The standard gzip manifest](evidence/type-resolution-pilot-001/manifest.json.gz) maps2,455 complete source/proof/control/CLI files into a384,772-byte standard tar/xz archive, SHA256 `8c79cd2a0b5115fb6dc0ef9441041ad3806269a5769907e3d680011330f1cfa7`. Every member is roundtrip-checked against the original bounded file and manifest. Omission/corruption controls reject. Reproducible compiled caches are excluded; private raw source, proof exports, inputs and outputs remain intact.

The first smoke run remains a real failed proof attempt caused by missing explicit `Except.bind` unfolding. Correcting the proof tactics preserves the resolver definitions; the next smoke and both final proof subjects pass. All six expected negative controls remain operational exit1 outcomes with their exact rejection evidence; they are not relabeled successful product executions.

Two qualified closed test-cache batches retain complete standard gzip copies of80 integration-test executables before reclamation, freeing252,585,306 and120,127,000 bytes. Plans/results retain original paths, raw/gzip hashes, modes/owner/timestamps and restore instructions. Current applications, semantic sources, proof exports, SDKs and protected historical artifacts are excluded.

Phase32 and the176MiB evidence profile remain unchanged. No cumulative clock, resource cap, product contract or failed outcome is reset. Native source and runtime behavior are unchanged; quality017 and the previous196.1/236.8ms endpoint result remain applicable. That performance result still misses50/100ms.

## Remaining production obligations

`RegistrySound` is a necessary descriptor/name-binding premise, not declaration construction, duplicate-namespace admission, correct hash derivation or a complete admitted-program certificate. Full wire decoding, schema/reference metadata, scopes/contexts, evaluation safety, original diagnostics/observations and actual Rust/library correspondence remain required. Complete native P1–P8/Safety, reference/reuse integration, performance/lifecycle and independent release are still open. T007 and every whole-product proof row remain unchecked.

The final supervised source/package check (`type-resolution-final-check001`) closes0 with unchanged source, empty owned trees/groups and no leftover kill. It rederives the complete ten-root/control/native index, checks every public archive member with omission/corruption rejection, and rechecks quality017 against all1,630 current native inputs and actual CLI/consumer executable identities. Full receipt/logs remain public evidence.
