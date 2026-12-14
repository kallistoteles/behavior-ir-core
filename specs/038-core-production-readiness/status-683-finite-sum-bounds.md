# Finite decimal Sum bounds and representation approval

The proof uses the existing representation-verification trial `158c995bd9e3cc06a19cb88d99e3bd9e57f3bd1a`. It binds the actual noninteger Sum branch and the numeric guard before fixed-scale result conversion. The numerical source and the actual public verification call are the Stage 682 subject.

The independent rational model sums coefficients at a common decimal scale. The reduced denominator divides the common power of ten, and reducing the fraction preserves the upper bound on the numerator's magnitude. A count below (2^{64}) adds at most 20 decimal digits. The theorem relates these bounds to the emitted saturating arithmetic and the denominator's bit length. Acceptance supplies the range conditions needed to recover the mathematical sizes from the word bounds.

The public-entry theorem applies when the analysed term has finite scale and coefficient bounds, the actual terms have coefficients within those bounds, and the reached primitive operations obey the stated contracts. It establishes both numerator and denominator bounds for the rational sum. If scale or coefficient information is absent, the emitted branch uses the maximum word value as a refusal sentinel. A later result conversion preserves an earlier refusal.

Twelve roots replay in a fresh Lean kernel. The substituted proof is rejected. Replacing the unknown-denominator refusal sentinel with the accepted bit limit also fails the correspondence proof.

The two existing native Rust builds yield identical results for nine independently predicted sums. The cases include zero, negative and normalized decimal coefficients, scale 28, the signed integer minimum, and an unbounded denominator. Each full derived bound and verification result is compared.

The primitive contracts, the link from every runtime term to its coefficient bound, and the remaining numeric operations remain part of the production qualification. The measured runtime remains `f991097c41674442399c5141b2b660d536ddb47b`, and the ledger records 15 complete and 37 open. [Production readiness assessment](readiness.md)

[Evidence manifest](evidence/finite-sum-bounds683/archive-index.json) · [Packet verifier](evidence/finite-sum-bounds683/verify_packet.py)
