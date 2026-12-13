# Public text admission composition

The exact Rust extraction now begins at the public `admit` function and reaches parsing, the wire-profile gate, the recursive command length check and the in-memory admission caller. The recursion runs in the same Lean model as its callers. The proof of the command route directly invokes the recursive traversal theorem at `$`, closing the earlier premise that supplied the result of the entire walk.

The text-entry theorem shows that the caller uses its supplied text, translates a decode refusal through the existing reporter and enters module admission only after decoding succeeds. A structural length refusal reaches the public caller before declaration resolution, graph ordering or module construction. The raw decoder, serialization, lower-level formatting and map contracts, diagnostic rendering, and downstream admission stages remain explicit assumptions.

Six Lean roots pass replay in a fresh kernel. The input-binding proof rejects a version of the emitted text entry that substitutes a different value before calling the decoder. The formatted Rust variant preserves **67,293** native admission reports from the previous trial.

The checked source tree is `71b9b94c40add89303002bf015da0e46ad2aa6db`. Compared with the preceding trial, Rust changed only through the line wrap required by `cargo fmt`. The normal source checkout initially failed the format gate on that line. The formatted tree passed the format and Clippy gates before entering the workspace tests. Full release qualification remains open. [Exact format correction](evidence/public-text-admission545/format.patch)

[Evidence verifier](evidence/public-text-admission545/verify_packet.py)
