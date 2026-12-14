# Exact Session history checks

The isolated Rust trial `f6fef8a46fe2b8701287c0b72c1cd58bb028d6f9` starts from the measured runtime tree `f991097c41674442399c5141b2b660d536ddb47b`. Its source change separates exact history decisions from the Session's borrowed Store handle. The trial still reads the stored event before consulting the current head. It preserves the rule that an exact event and an exact current head are required for continuation.

Strict Charon extraction and Lean emission cover the actual `require_observed_head`, `history_matches`, Rust-derived `HistoryRef` equality and the moved-history error constructor on the trial. The proof checks all five coordinates of a history reference. A changed record fails the guard even when the data state is identical. A head lookup failure quarantines the Session and preserves the exact original error. An exact parent keeps the existing status. Ten roots replay in a fresh default Lean kernel. The substituted wrong proof for the complete observed-head decision is rejected. Native string comparison and conversion remain explicit premises.

All 84 existing tests in the Session protocol, Session documents and replay authority suites pass on the same trial. A separate direct native observation checks the guard across five initial statuses, changes to each of the five coordinates, a matching reference and a backend read error. The independent expectations match all 35 outcomes.

Strict Charon extraction also reached both original Session methods and the joined trial methods on their exact native source trees. The emitter reports a borrow-cycle error at `require_current` and an unsupported nested borrow at the joined `accepted` wrapper. Their receipts preserve the remaining translation boundary. Full-P4 correspondence still requires binding these checks to actual backend observations, commit reconciliation and Session lifecycle state. The measured runtime remains unchanged. [Current production assessment](readiness.md)

[Evidence manifest](evidence/session-guards677/archive-index.json) · [Packet verifier](evidence/session-guards677/verify_packet.py)
