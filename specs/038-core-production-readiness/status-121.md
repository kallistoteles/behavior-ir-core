# Core038 status 121 — exact decimal constructor

Lean now checks the output of the generated original library constructor
and its successful caller. For `handle_data` with `HAS = true`, a
magnitude below `2^96` and a scale at most 28, the result contains:

| Field | Verified value |
| --- | --- |
| Low word | Magnitude modulo `2^32` |
| Middle word | Magnitude divided by `2^32`, modulo `2^32` |
| High word | Magnitude divided by `2^64` |
| Flags | Scale times `2^16`, plus `2^31` when the sign is negative and magnitude is nonzero |

Division here is integer division. The separately checked
`from_parts` theorem preserves all three supplied words and confirms
that it clears the sign at zero and preserves the supplied sign for
a nonzero magnitude. For example, a
negative sign with zero magnitude and scale 4 leaves flags `4 * 2^16`.
The original constructor and caller bodies are the unchanged generated
files from experiment 120.
[Proof](inputs/decimal121/DecimalConstructor121.lean) ·
[Generated original library functions](inputs/decimal120/generated/Funs.lean).

A concrete UTF-8 conversion implements the external string-model
interface. A separate theorem verifies exact text preservation for
a borrowed string with the represented bytes of a valid UTF-8 text.
Physical allocation, allocation failure and native provenance remain
outside that model. The successful `HAS = true` constructor theorem
takes the numeric branch.
[External definition](inputs/decimal121/FunsExternal.lean) ·
[Standard library source boundary](evidence/decimal-constructor121-controls.json).

A fresh replay compiled five source files, checked 25 compiler
artifacts and independently pinned three theorem types. The default
kernel accepted 5,231 exported declarations and rejected a changed
`handle_data_exact` proof with a type mismatch. The only reachable
axioms are the standard Lean axioms. The two retained proof streams
were each 26,045,237 bytes before compression. Both copies were checked
against the original bytes and synchronized. Two independent read-only
reviews confirmed the scope. Earlier failed elaboration attempts are
retained.
[Expected theorem types](inputs/decimal121/Audit121.lean) ·
[Replay evidence](evidence/decimal-constructor121-proof.json) ·
[Earlier attempts and controls](evidence/decimal-constructor121-controls.json).

The original decoder's remaining proof must show that valid text
reaches this constructor with the components established by experiment
119. Full-decoder translation remains open. Production still uses
the original parser and the one-pass candidate still needs integrated
Core and performance validation. There are 15 complete tasks and
37 open.
[Current readiness assessment](readiness.md).
