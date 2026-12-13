# Stage 576 — Exact derived declarations with the explicit parameter callback

The derived section now has a source-bound proof for name, kind, ordered parameter decoding, expression, optional declared type, location and remaining-key checks. The proof covers the exact accepted result and first refusal. An absent type stays absent. A present value goes to the type reader, including an explicit JSON null. Ordered field reads consume the actual slots of the local declaration object. The same candidate also satisfies the checked constraint section.

The original direct reference to the parameter reader triggered a higher-ranked lifetime limitation in the strict emitter. In this trial, an explicit closure calls the same Rust parameter reader with the original input and path. The exact candidate is commit `c41dbae39114b755df4d5db24cf307be44157616` and tree `1d3a1c56aec5e38c7e0ec1c086f28690de0cdfe8`. The [original-source constraint result](status-575-constraint-declarations.md) remains available on the preceding ordered-list candidate.

The strict extraction reached the public admission entry and both actual section bodies. Seven theorem roots for the declaration routines passed in a fresh default Lean kernel. The independent replay rejected an invalid theorem. Changing the model to classify a derived definition as a rule also broke the correspondence proof. The parameter, expression, type and location readers retain their named interface contracts. The public assembly over those interfaces remains open.

The locked release comparison matched 65,536 graph observations and 1,752 additional original admission observations byte for byte. All 96 focused declarations also matched, including 82 exact first-error expectations. Scoped release Clippy completed with warnings denied. The callback variant remains separate from the performance and deployment trees.

The [evidence packet](evidence/expression-declarations576/archive-index.json) includes the exact source patch, generated Rust extraction, Lean model and fresh kernel controls, and native comparison and Clippy receipts. Run `python3 -B verify_packet.py` from that directory to recheck the archived bindings.
