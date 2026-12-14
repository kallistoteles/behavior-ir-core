# Typed scalar decoding and lazy field observations

The fixed Stage 691 Rust tree `10f37e12d8138a59176ce9c96cd47c72f520ca3f` supplies the exact source for the combined scalar, field, fallback and Sum translation. The decoder proof covers each Core scalar type constructor, matching JSON kind checks, signed integer acceptance, decimal conversion, enum membership, identifier strings, nominal representation, optional absence and type-specific error selection.

For field operands the composed theorem keeps the updates to the observed-field and fetched-entity maps. A JSON null of optional type enters the default with those updates. A scalar decoding error reports its contextual diagnostic and stops before reading the default. The ordered Sum theorem uses the same typed field reader and the existing arithmetic and first-error law.

The proof states the `Result::or_else` law and uses the named JSON, decimal, string, collection and message primitives. Decimal parsing and error text formatting are external to this extraction. Concrete field schema lookup, contextual diagnostic formatting, dispatch for bound and created entities and the general evaluator remain open.

Nine proof roots pass fresh kernel replay. The kernel rejects a substituted proof, and the original proof rejects an option model that maps JSON null to boolean false. Forty-one independently specified cases match byte for byte on the original and trial Rust libraries. These include the signed integer limits, decimal precision and fractional-digit limits, successful false and zero values, optional null and type-specific errors. The nominal decoder accepts an underlying decimal with extra fractional digits at this stage, leaving fixed-scale enforcement to its owning operations.

The Rust trial remains unselected. The measured release candidate and the production ledger at 15 of 52 requirements complete carry forward from Stage 691.

[Production readiness assessment](readiness.md) · [Evidence manifest](evidence/typed-scalar692/archive-index.json) · [Packet verifier](evidence/typed-scalar692/verify_packet.py)
