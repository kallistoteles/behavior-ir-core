# Core038 status 123 — exact-mode decoder composition

The mathematical model of the original decoder now reaches the checked
constructor with the same coefficient, scale and sign as the extracted
one-pass scanner on every input admitted by the original lexical gate.
The constructor then produces the exact three magnitude words and
flags, including zero-sign normalization.
[Composition theorem](inputs/decimal123/DecimalComposition123.lean).

The model follows the original choice of mode at 18 input bytes,
including an optional sign and point in that length. It accumulates
each digit, checks the active width, updates the scale and switches to
the wide path for the next byte when the original threshold is reached.
The integer-group proof accounts for the pending point before the
fractional group. The fractional proof distinguishes the final digit
from a digit with remaining input, so it handles scale 28 exactly.

The proof derives the required invariants from the original lexical
gate. These include the coefficient bound, the 64-bit bound for short
input and the fractional-scale bound. It also checks that the original
constructor's scale can be narrowed to eight bits without changing
the value.
[Digit-group and admitted-input proofs](inputs/decimal123/DecimalExactModes123.lean) ·
[Prior arithmetic and constructor results](status-122.md) ·
[Constructor proof](status-121.md).

The selected-root replay rebuilt three source files, checked 15 fresh
compiler artifacts and 130 pinned imports, and exported 7,639
declarations. The default kernel accepted all three roots and rejected
an altered composition proof. Only standard Lean axioms were used.
Both 38,220,954-byte streams were losslessly retained and checked.
Two independent read-only reviews verified the scope and evidence.
Three earlier failed elaboration attempts are retained.
[Expected theorem types](inputs/decimal123/Audit123.lean) ·
[Replay evidence](evidence/decimal123/proof.json) ·
[Complete import identities](evidence/decimal123/proof-imports.json) ·
[Retained controls](evidence/decimal123/controls.json).

The control model is hand-written from the identified original source
branches. Its guarantee starts with admitted input. The 113-body
extracted program still needs a correspondence proof for the actual
byte dispatch, numeric loops and error branches.
Production continues to use the original decoder. Integrated Core
validation and measurements remain open, with 15 complete tasks and
37 open.
[Current readiness assessment](readiness.md).
