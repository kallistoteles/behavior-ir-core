# Bound parent candidates in closed derived aggregates

The exact measured source `f991097c41674442399c5141b2b660d536ddb47b` fails an admitted action when a closed derived Sum reaches a bound member during preconditions. For the directed case the initial sum is 14 from a bound value of 9 and an external value of 5. The action changes the bound value to 2 and creates a value of 11. The resulting sum is 18. The same Sum directly in the precondition and postcondition yields the expected decision and observes the bound field.

During a derived call the evaluator installs a fresh lexical parameter map. The binding index names the action's root parameter, and the parent branch of candidate field selection looks up that name in the lexical map. A closed derived item has an empty map. The evaluator reports `EVALUATION_ERROR` during the precondition, even though the authoritative parent entity is bound.

The 16 directed cases cross IR versions 0.7 and 0.8, external whole-row and field responses, expected child totals 18 and 19, and inline and derived forms. The measured candidate and two detached research trials produce byte-identical complete decisions and provider traces. The eight inline controls yield four ALLOW and four DENY decisions. The eight derived calls all give ERROR. The measured baseline reproduces each archived decision exactly.

A separate parent-binding trial borrows the immutable root state and records a bound observation in the root frame. It reproduces all eight inline controls byte for byte and corrects all eight derived cases, with values 14 and 18, the real binding's field observation and no parent fact for the created row. The same trial rejects exact replay of all eight old affected decisions at the first differing derived entry. The current record profile therefore needs a compatible persisted execution selection before adopting the correction. The trial passes 76 tests across eight existing integration suites. The unselected trial has no new 65 ms timing qualification.

Strict translation of the unchanged full evaluator reports unsupported dynamic trait types. A separate routing experiment extracts the Rust phase-specific selection and contextual scalar decoding once it isolates the dynamic adapter and declares the recursive value clone boundary. Full mathematical correspondence of the concrete evaluator and the parent-binding trial remains open.

[Production readiness assessment](readiness.md) · [Evidence manifest](evidence/bound-parent693/archive-index.json) · [Packet verifier](evidence/bound-parent693/verify_packet.py)
