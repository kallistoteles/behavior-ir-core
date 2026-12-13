# Recursive wire length correspondence

The complete extracted Rust length walk agrees with the recursive JSON specification under explicit library contracts. The proof follows the data structure by induction. It checks each container before its contents, visits array children at increasing indices, and visits each object key before its child in the order supplied by the map iterator. The first refusal is carried unchanged out of the walk. The index guard also establishes that incrementing a live array index is representable.

The private trial tree `bb1960c9798fec149b4323bc8435714aee311beb` moves the two format expressions into private helpers. Extraction keeps the recursive walker and both loops transparent, with explicit boundaries for the two helpers. All four emitted Lean modules compile. Six proof roots pass fresh-kernel replay. A version of the emitted walk that passes an object's parent path to its child is rejected by the proof. [Exact Rust patch](evidence/recursive-wire-length544/wire-path.patch)

The trial matches **67,293** native public admission reports. It also matches the first-error oracle in **27,378** reduced-cutoff cases, including **10,374** refusals. The native harness checks six exact path strings covering a multi-digit index, the platform's maximum index, Unicode, an empty key, and punctuation and control characters. Reversing key order or visiting a child before its key changes the expected first error in the negative controls.

The complete traversal theorem depends on the named lower-level contracts for formatter output, UTF-8 views and lengths, sorted map access, and error construction. The native comparisons exercise these behaviors within the recorded scope. The next source-proof step is to establish the remaining library contracts and use the theorem in the public admission proof.

[Evidence verifier](evidence/recursive-wire-length544/verify_packet.py)
