# Ordered list decoding and exact first refusal

The original Rust list decoder uses `Iterator::collect` on a fallible iterator. Its source was acquired under strict settings. Lean emission encountered a missing `collect` method in the formal interface for Rust iterators.

The trial on tree `d5700c0ecc138a5844cc7483d35c69566b473240` implements the same list order directly. For each indexed input, it calls the decoder with that item's path, appends successful values, and returns the first refusal. The explicit loop translates under the same settings. Its proof relates the iterator cursor, current index and decoded prefix. Three roots pass fresh Lean kernel replay, including the exact first refusal. A substituted proof is rejected.

The ordered candidate matches **67,288 complete reference reports** and passes **65 focused comparisons**, including nested failures at indices 0, 1, 7 and 128 and successful arrays with distinguishable element order. The proof retains contracts for the item's callback and the formatting of its indexed path. The canonical and resident qualification runs target the preceding assembly tree. [Rust diff](evidence/ordered-list551/ordered-list.patch) · [Evidence verifier](evidence/ordered-list551/verify_packet.py)
