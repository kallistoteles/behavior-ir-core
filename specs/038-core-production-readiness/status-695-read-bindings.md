# Nested bound fields in reads and exact archived responses

Fresh reads use the immutable root state when they reach a bound candidate in a nested evaluation frame. The observed read names the root binding. The engine includes `evaluation_profile: behavior.nested_bound_fields.v1` only if a read reaches this rule. This is a closed evaluation discriminator inside either existing read record format. The existing read identity calculation includes it, and replay checks the discriminant and reproduces the complete returned record. A record without the field still selects its original evaluator. Invocation replay and the Store's prepared read replay use the same module-bound selector.

Six cases cover Wire 0.7 and 0.8. The two inline controls produce 14 and match their earlier records byte for byte. The two closed derived items previously returned an evaluation error. The two shadowing cases previously returned 95 and attributed the read to the shadowing input. All four corrected cases return 14, with the read attributed to the actual bound entity. Both prepared provider replay and standalone replay reproduce all six old and all six new records. A substituted profile with a recomputed identity is refused, and an unknown profile value is refused.

For each wire version an earlier binary writes its original invocation response to a Journal operation. A new process using the trial recovers that original read byte for byte and validates both direct and invocation replay. The trial then retains a corrected read. Another fresh process reproduces and delivers the corrected response byte for byte. Each journal remains at genesis throughout, with unchanged event file contents. The same read trial reproduces all 16 action profile decisions and replay outcomes from Stage 694 byte for byte.

The locked Core and Store run passes 348 tests across 24 suites. Five were ignored by their existing annotations. The scoped launcher uses the repository's pinned Python environment for the independent JSON Schema tests.

The combined formatted candidate updates the read v2 and decision 0.8 JSON schemas to describe the two profile fields. An independent validator accepts 38 extracted archived and corrected records and refuses unknown or null values for either field. The candidate tree including those schema updates is `6913f619654afcaf8783ce6852f19f547fb37020`. Its canonical quality and resident latency qualification run separately from the native trial.

The exact trial tree is `c4828dca39713a5ce65f573f5832423081427c8b`. This is a research trial. Actual-source mathematical closure, intended-device validation and resident timing on a combined release candidate remain open.

[Production readiness assessment](readiness.md) · [Evidence manifest](evidence/read-binding695/archive-index.json) · [Packet verifier](evidence/read-binding695/verify_packet.py)
