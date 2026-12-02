# Checkpoint052 — explicit evaluation/admission boundary

**Six independent model roots and 2,560 actual CLI cases now establish a concrete missing premise: normalized typing alone does not establish evaluation type safety. Production admission already rejects the malformed declaration used in the counterexample. No runtime mechanism or product behavior changes in this increment.** Full production readiness remains open, with 15/37 tasks closed.

## Mathematical result

`Core038.EvaluationTyping` constructs a nominal descriptor with Boolean underlying type and a declared decimal scale. The existing normalized typing judgment admits a decimal-to-nominal wrap with that descriptor; the independent evaluator returns decimal zero, which cannot represent the advertised Boolean-based nominal. The counterexample is deliberately outside admitted native programs. It does not identify a production admission defect.

The module also specifies the necessary nominal shape conditions enforced by the actual resolver: permissions require a numeric underlying primitive; a declared scale requires Decimal and a value at most28. A universal theorem equates the Boolean shape checker with those propositions. This covers neither name/registry/digest validity nor complete admission.

The six independently expected roots ET01–ET06 pass fresh selected-root transitive-dependency kernel replay over4,364 declarations, exact theorem-type audit, allowed-axiom audit and an invalid-proof rejection. A benign source comment changes the subject and all six roots pass again. The checker explicitly reports `all_imported_constants_rechecked: false`; no whole imported-environment theorem is claimed. [The derived result](evidence/evaluation-typing-001.json) binds the exact sources, receipts and proof results.

Four discriminating controls close normally at the expected checks: a weakened theorem fails the independent expected-type audit, an injected assumption fails the transitive-axiom audit, omitting the Decimal restriction fails `nominal_shape_exact`, and returning Boolean false from wrap fails `malformed_wrap_evaluates` with an unsolved False goal. The last mutation additionally produces unused-simp-argument diagnostics; its semantic contradiction is independently identified rather than counting a linter failure as the control.

## Actual native boundary comparison

The unchanged CLI from current native quality017 processes all2,560 combinations of IR0.4–0.8, four primitive types,16 permission subsets and eight scale choices: absent,0,1,28,29,255,256 and maximumu64. There are410 accepted and2,150 rejected cases. Every rejection matches the complete expected AdmissionResult, messages, locations, error order and exit2. Accepted cases check success, empty errors, nominal item presence and exit0; declaration/program hash derivation is not independently established.

The actual resolver can retain a temporary scale-less descriptor to avoid cascading errors, but any collected admission error prevents an admitted module. This distinction must remain in a complete admission model. The shape predicate and finite matrix must not be substituted for that model or for a universal Rust/Lean theorem.

`evaluation-typing-native-quality001` rederives unchanged quality017: all1,630 native inputs, complete canonical041 logs and actual CLI/consumer executable identities still match. No native source, API, observation, identity, trust or finality change occurred. The previous196.1/236.8ms endpoint result remains the latest measured performance and still misses50/100ms.

## Retention and failed attempts

The [standard gzip manifest](evidence/evaluation-typing-pilot-001/manifest.json.gz) maps10,791 complete copied-source/proof/control/native-input/output files into an8,007,452-byte standard tar/xz archive, SHA256 `106344e807e673584bf00684127154d65640b470306e8b70c212a26c2e00306a`. Every member is roundtrip-checked against the original bounded file and manifest. Deliberately omitted and corrupt manifest entries are rejected. Only reproducible compiled caches are excluded; private raw source/proof/CLI evidence remains intact.

The initial smoke run remains a real failed `rfl` proof attempt; the corrected explicit simplification elaborates. The first proof and first axiom-control attempts remain CacheGrowthLimit failures. The axiom attempt required killing leftovers before its tree/group closed and is not accepted as an axiom rejection. Its separately named retry completes and reaches the actual axiom audit. No failed result is promoted.

Qualified private cache preservation retains exact bytes, modes, ownership and timestamps before reclamation: two library batches reclaim23,482,129 and27,056,046 bytes; three test-executable batches reclaim181,396,306,370,509,952 and138,403,536 bytes; three closed checker executables reclaim236,765,112 bytes. Each standard gzip is synced and completely roundtrip-verified before unlink. Sources, proof exports, SDKs, current CLI/consumer applications and protected historical artifacts are excluded. [ARCHIVE.md](evidence/ARCHIVE.md) records restoration paths and conditions.

## Resources and remaining work

Prospective amendment007 changes only retained evidence160→176MiB, preserving every compute/cache/temp/free-space/time bound and the original clocks. Its actual missing-selector red and four amendment controls are retained. The amendment's initial rejected preparation is recorded separately. Phase32 extends only cumulative admission244800→252000seconds, preserving the original identity, exact predecessor and every per-run/resource limit. The real missing-selector red precedes exactly three adapter edits; all six clock/chain/forgery/budget/default/expiry controls pass.

The next semantic obligation is an explicit admitted-program/declaration/context relation and its composition with evaluation. Complete native normalization/reference/reuse, original diagnostics/observations, actual-source P1–P8/Safety, latency/lifecycle and independent release remain required. T007 and every whole-product proof row stay open. This checkpoint makes a missing premise explicit; it does not close general evaluation safety or production readiness.

The final supervised source/package check (`evaluation-typing-final-check001`) closes0 with unchanged source and empty owned trees/groups. It independently rederives the six-root/control/native result index, roundtrip-checks all10,791 public archive members with omission/corruption rejection, and rechecks unchanged native quality017. Its full receipt and logs remain separate public evidence.
