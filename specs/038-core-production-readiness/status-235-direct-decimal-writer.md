# Stage 235 — Direct decimal writer

The one-file experimental tree `7c770fef1413d51663b23a3e5a28094b3ec64dde` renders the little-endian decimal digits returned by `BigInt` in descending order. It drops only the zeroes covered by the fractional scale, emits the decimal point at the scale, and pads with leading zeroes when needed. The first direct version still hit an Aeneas error for the byte-to-character cast. A fixed ten-character alphabet gives a strict whole-function translation with exit 0. Both Rust variants reproduce the independent long-division results. [Source patch](./evidence/direct-decimal-writer235/formatter-only.patch) · [Earlier formatter evidence](status-234-exact-format-caller.md)

Lean checks both generated loops and their composition in `write_decimal_digits`. The least retained digit is bounded by the scale and the input length, all discarded digits are zero, and a remaining fractional digit at that position is nonzero. Removing those zeroes preserves the scaled value. Given decimal input digits and sufficient word width, the composed writer emits the specified sign, decimal point and digits. Five theorem roots and their selected 6,674-declaration closure pass fresh default-kernel replay. A substituted proof term is rejected. [Trim and value](./evidence/direct-decimal-writer235/DigitTrimProof.lean) · [Writing loop](./evidence/direct-decimal-writer235/DigitWriteProof.lean) · [Composition](./evidence/direct-decimal-writer235/DigitFormatProof.lean) · [Expected result type](./evidence/direct-decimal-writer235/DigitFormatExpected.lean)

The native result matches the original source and independent arithmetic oracle in **59,661 cases**. The misplaced-point control fails. All 202 admission fixtures, 512 dependency graphs and 91 focused Rust tests pass. Eight alternating measurement pairs compare the formatter helpers in the same process, in nanoseconds per operation.

| Case | Reference median | Candidate median |
| --- | ---: | ---: |
| small | 522 | 244 |
| large | 4760 | 4583 |

The checked writer uses concrete Lean models for empty string creation and character append. Native allocation, correspondence of the library BigInt decomposition, and the zero case's display operation remain outside this proof. The result qualifies the direct writer as a candidate. Complete endpoint performance, whole Core correspondence and supported deployment qualification remain open. [Audit and controls](./evidence/direct-decimal-writer235/audit.json) · [Reproduction archive](./evidence/direct-decimal-writer235/archive-index.json) · [Release candidate disposition](status-225-current-candidate-acceptance.md)
