# Sum default evaluation and first-error order

A public fixed-scale read uses an optional amount whose default divides by a row field. The independent oracle checks seven complete records. A present amount skips the default, an absent amount can fail before the addition, and an earlier fixed-scale overflow can stop evaluation before a later default reads its divisor. The returned diagnostic, query members, observed fields and final value match on four Rust builds. The indexed trial also reproduces all 18 earlier ordered Sum records.

The source-bound addition proof checks signed additions against the 64-bit range. It relates the exact addition to a rational sum and checks that a successful fixed-scale range test retains the exact accumulator. Addition refusal precedes the fixed-scale test. The finalization proof keeps an Exact result as Exact and follows the original conversion for the other reached result types. It uses explicit contracts for lazy option handling, rational arithmetic, the fixed-scale operation and error rendering. Nine roots replay in a fresh Lean kernel, and both the substituted proof and a stale accumulator control fail.

The initial source trials reached toolchain limitations for an early return and for a borrowing slice iterator. An explicit index admits strict extraction of the complete Sum helper and loop. The generated Lean modules typecheck, and five generated definitions connecting the loop to the checked numerical operations agree with the step capture. The ordered loop and its callback still require a mathematical correspondence proof. The indexed trial remains unselected.

The break-style trial also passes 37 tests from six locked integration suites. The measured runtime remains `f991097c41674442399c5141b2b660d536ddb47b`, and the production ledger records 15 complete and 37 open. [Production readiness assessment](readiness.md)

[Evidence manifest](evidence/sum-default-order688/archive-index.json) · [Packet verifier](evidence/sum-default-order688/verify_packet.py)
