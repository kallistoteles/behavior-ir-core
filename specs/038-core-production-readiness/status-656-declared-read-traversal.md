# Stage 656 ordered declared-read admission

The actual Rust declaration pass translates on trial tree 3c14b7cff8de550e0a55e0b789b912331dc601aa. Stage 655 isolates validation and insertion of one declared read. Stage 656 places the existing loop and its empty registry in one function. Eight reusable native bodies, including all namespace checks and the Stage 655 read operation, are identical in the two extractions.

The same-tree Lean proof binds the actual loop to an ordered fold over the original read declarations. It starts with an empty registry, passes each preceding registry and diagnostic sequence to the next declaration, and returns both final values. The per-read theorem checks exact namespace and repeated-name refusals, retains a previous declaration on refusal, and inserts only a successfully typed read. The proof names the remaining typechecker, collection and formatting contracts and requires capacity when appending a diagnostic. A fresh kernel checks eight roots and rejects a substituted proof for the complete traversal. [Evidence index](evidence/declared-read-traversal656/archive-index.json) · [Receipt verifier](evidence/declared-read-traversal656/verify_packet.py)

The candidate matches all 16 directed namespace cases and all six registration cases. A failed body leaves its name available. A subsequent successful occurrence claims the name. Later occurrences report the repeated name before evaluating their bodies. All frozen public corpora, 41 scoped tests, 40 dedicated read tests and scoped Clippy pass.

The same candidate matches 35 previously archived full module observations byte for byte, across 474 items. The independent oracle reproduces both module hash domains and verifies the names and dependency order, including mixed read and command modules.

With the representation and declared-read passes at their explicit boundaries, the outer translation interprets and post-processes all 159 transparent functions. Lean emission then stops at the unsupported iterator chain used to assemble action identity inputs. Whole-module composition and integrated release qualification remain open.
