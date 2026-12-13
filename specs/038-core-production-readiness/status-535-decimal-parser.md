# Stage 535 — Plain-decimal parser

The proof now follows the actual Rust parser from the input bytes through the decimal constructor. It removes one initial ASCII minus, splits on the first ASCII dot, requires a nonempty integer part and a nonempty fractional part when present, and accepts only ASCII digits in those parts. Separate checks bound significant digits and fractional places. The theorem preserves the exact signed coefficient and scale at the decimal representation boundary.

An accepted coefficient has absolute value below `2^96`, and its scale is at most 28. The byte-to-string bridge substitutes this parser proof into the native JSON decoder. The remaining numerical primitive is the exact constructor supplied by the pinned `rust_decimal` dependency. The proofs also state the standard collection, UTF-8 indexing, and integer-conversion laws they use.

| Validation | Result |
| --- | --- |
| Exact subject | Tree `c2a81437f625787a1a4020986b07919d5efe6ead`, the Stage 534 Rust candidate. The parser source and all 23 emitted definitions are bound to that tree. |
| Lean | Ten theorem roots pass replay in a fresh default kernel. The replay rejects a substituted JSON composition proof. The emitted controls using a comma separator or skipping the fractional-length check both fail the corresponding proof. |
| Direct native comparison | Two different compiled observers match an independent byte-grammar and integer oracle in all 12,538 cases. This includes 573 accepted values with exact mantissa, scale and normalized text, and 11,965 exact refusals. |

The corpus includes ASCII signs, dot placement, Unicode characters outside the decimal grammar and ASCII control characters, independently varied integer and fractional lengths, and long leading zero sequences. The previously published literal-dispatch evidence retains its complete public observation checks. [Evidence index](evidence/decimal-parser535/archive-index.json) · [Literal dispatch](status-534-literal-decoding.md)

General cycle-search completeness, whole-release correspondence and qualification in the intended storage and deployment configuration remain open. The integrated guest ext4 measurements satisfy **p95 ≤ 65 ms** in all five frozen cells. [Integrated release measurements](status-262-integrated-projection-release-validation.md)
