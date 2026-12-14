# Candidate field observations and provider calls

The trial isolates candidate selection and the evaluator's existing lazy raw field acquisition from the dynamic provider. The outer evaluator still selects bound and newly created values, processes provider errors, and decodes each acquired raw field. The extracted helper returns the exact candidate identity, the raw value or provider error, and both updated maps.

The correspondence covers observed-field hits, whole-entity cache hits, a missing whole entity retained in the cache, fallback to the field provider, and preservation of the observed-field map on provider failure. A field in an acquired entity takes precedence over a direct field call, including an explicit JSON null. Once a field is recorded, a second read returns the same raw value without another provider call. The proof uses named string, JSON and map contracts. The emitted Lean output only needed qualification of two references to the error type shadowed by the provider argument.

Seven roots replay in a fresh kernel. The substituted proof fails, and the unchanged proof rejects a model that loses an already observed field. Ten complete public read cases give byte-identical records, provider calls and replay results on the original, borrowed-reader and field-helper builds. Independent checks cover whole rows, field fallback, explicit absence, a malformed raw value and a numeric failure before further reads.

Nine cases replay exactly. In the remaining legacy case, the live provider's error text appears in the returned record, while the saved facts contain no answer for the failed request. The fresh replay correctly refuses exact reproduction at the differing diagnostic. This reproduces the baseline v1 behavior without changing accepted historical products.

The field-helper trial also preserves all 25 preceding Sum read records and passes 76 tests from eight locked integration suites. Full correspondence for the evaluator's concrete callback and observations remains open. The trial remains unselected, the measured runtime is `f991097c41674442399c5141b2b660d536ddb47b`, and the production ledger records 15 complete and 37 open. [Production readiness assessment](readiness.md)

[Evidence manifest](evidence/candidate-field690/archive-index.json) · [Packet verifier](evidence/candidate-field690/verify_packet.py)
