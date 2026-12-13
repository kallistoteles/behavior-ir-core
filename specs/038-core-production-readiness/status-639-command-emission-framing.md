# Stage 639 — Exact checked command emission bytes

The current assembly trial reuses the established checked count and UTF-8 text operations. Their Rust functions now return unit on success. The two chained callers perform their checks in the original order. Eight emitted definitions for the checked count, text and associated errors match the earlier framing proof.

The actual Rust emission encoder translates and compiles in Lean on tree `0a4fd9d516dda42a7680899b17c2ece9a175f15d`. Its native loop writes the declaration digest, guard digest, four-byte count and each field's UTF-8 name and expression digest in order. The result preserves the full body and binds its identity to SHA-256 over the fixed emission domain, the zero separator and that same body under the explicit finalization contract. The proof covers buffers and counts within the stated bounds and confirms that a refused field returns its error immediately. Ten roots replay in a fresh default Lean kernel. The independent replay rejects a substituted proof of the complete emission result. [Earlier framing proof](status-302-checked-command-framing.md)

Separate locked release builds reproduce 65,536 graph reports, 513 complete directed payload observations and 1,787 further observations. The candidate passes 54 command contract tests, including the independent binary identity oracle, and scoped release Clippy.

The wider assembly translation reports the source-location scan for synthesized reference constraints as its remaining diagnostic in this run. Full module assembly correspondence, refinement of the SHA-256 library and production qualification remain open. [Evidence index](evidence/command-emission-framing639/archive-index.json) · [Archive verifier](evidence/command-emission-framing639/verify_packet.py)
