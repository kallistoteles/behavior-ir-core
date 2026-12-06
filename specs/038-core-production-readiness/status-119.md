# Core038 status 119 — exact decimal components

For every input that passes the original syntax checks, the generated
one-pass parser returns the coefficient calculated from the digits on
both sides of the decimal point, the exact number of fractional digits
and the leading-minus flag. A rejected input returns `none`. For
example, `-001.2300` yields coefficient 12300, scale 4 and a true sign
flag before construction. The original constructor controls how zero
is represented.

The proof defines the expected components from the original split into
whole and fractional parts. It shows that each scanner step preserves
the meaning of the unconsumed suffix. Together with the previous
acceptance theorem, this gives the exact components and exact rejection
over arbitrary represented input.
[Proof](inputs/decimal119/DecimalPayload119.lean) ·
[Expected theorem types](inputs/decimal119/Audit119.lean) ·
[Syntax equivalence](status-118.md).

The selected-root replay rebuilt two files and verified ten fresh
compiler artifacts, seven prior source files and 85 pinned imports. A
fresh kernel accepted the 5,693-declaration export and rejected the
altered proof for the first theorem with a type mismatch. The only
axioms are the standard Lean axioms. The controller and each child ran
with explicit CPU and address-space limits. Each 23,105,432-byte
stream was retained as a lossless compressed copy, decoded to the
original bytes and synchronized with the successful replay evidence.
The first local proof attempt failed on Lean elaboration. The second
explicitly established the scale equality and the cases for the
numeric guard and minus flag.
[Replay evidence](evidence/decimal-payload119-proof.json) ·
[Elaboration and limits](evidence/decimal-payload119-controls.json).

Two read-only reviews checked the theorem scope and verified the source
and replay evidence. The two closed raw proof streams from 117 were also
archived. The restored-byte checks, custody records and original
file metadata were saved before retiring the raw copies. This reclaimed
37,979,460 apparent bytes. The custody ledger lists both exact-path
restoration commands.
[Storage custody](evidence/decimal-custody119.json).

The existing production parser still uses the original library
decoder. Whole-parser equivalence still requires checking the actual
pinned library decoder from valid syntax to the same constructor
arguments. Both decoders use the same constructor, including its zero
handling. The coefficient candidate still needs a whole-Core run and
an end-to-end measurement. There are 15 complete tasks and 37 open.
[Current readiness assessment](readiness.md).
