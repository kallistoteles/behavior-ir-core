# Exact arithmetic for admission bounds

The bound operations determine what Core knows about a value before it decides whether storage can lose information. On the measured Rust tree `f991097c41674442399c5141b2b660d536ddb47b`, the proofs cover the actual `join` and `two_five_power` functions. On a separate trial tree `c0f7f4f1df994122b3b09e463765cd0f71f7cca4`, the proofs also cover the actual `combine` operation for addition, subtraction, multiplication and division. The trial replaces the higher-ranked use of `literal_parts` as a callback with a direct call in the same optional branch. Strict Charon extraction reached the original function, and the emitter stopped while translating the callback signature. The direct form emitted all three complete bodies.

The arithmetic proof derives the saturating addition and maximum laws, the joined bounds, decimal alignment for addition and subtraction, and scale and coefficient growth for multiplication. The division proof distinguishes a missing literal classification from a classified divisor. It composes the arithmetic with the actual factor-removal loops under the named normalized-literal and native library contracts.

For every nonzero represented magnitude, the factor proof establishes a positive residue with no factors of 2 or 5 and a decomposition into that residue and the two powers. It also proves that the case is classified as finite exactly when the magnitude is a product of powers of 2 and 5. The proof covers safe counters and loop termination. The zero case returns no classification. The clean kernel replays seven roots on the measured source and thirteen on the direct-call trial. Both wrong-proof controls are rejected.

The two optimized Rust test builds match byte for byte in 931 bound arithmetic cases and 18 factor cases. Each build independently matches the Python integer oracle, including signed extreme mantissas, unknown bounds, saturation and divisors with terminating and nonterminating reciprocals. The first test fixture included a decimal with too many significant digits for Core's parser. The corrected matrix uses a valid 28-digit decimal and retains the machine-word extreme cases.

The measured runtime tree remains unchanged. The recursive historical fact traversal and its first-diagnostic composition remain open, along with the runtime representation-safety computation and the complete production contract. [Current production assessment](readiness.md)

[Evidence manifest](evidence/numeric-bounds676/archive-index.json) · [Packet verifier](evidence/numeric-bounds676/verify_packet.py)
