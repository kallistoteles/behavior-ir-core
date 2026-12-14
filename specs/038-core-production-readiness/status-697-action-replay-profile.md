# Exact action replay profile selection

A one-file test candidate exposes the original action replay selector to strict Rust-to-Lean translation. The first attempt still failed because the translator could not join a borrowed text value across branches. The accepted trial uses an early error for a missing version and four direct reserved-field checks in the original order. Applying its review patch to `6913f619654afcaf8783ce6852f19f547fb37020` reconstructs `d4c33ce4acdae864b88b206fbfcd9cd714a8578e`.

Four roots passed a fresh Lean kernel check. The extracted Rust selector matches an independent version-and-profile table for every input under the named JSON and validation contracts. In particular, a failed current-record validation retains its exact diagnostic before any profile selection, the command archive requires the command module, and a legacy archive containing refusal evidence is rejected. The kernel refused a substituted proof. The unchanged correspondence proof also refused a model that leaves out the archived refusal-marker check. The generated function definitions compile byte for byte as emitted.

A separate optimized native build on the trial reproduces all 16 retained full action observations byte for byte. The comparisons include original and current exact replay, provider observations, current and prepared paths, unsupported profiles, and substituted profile markers.

The current and archived record validators remain explicit proof premises. Full replay evaluation and composition through Session remain open. The trial is a separate source subject. The combined release candidate continues the 65 ms qualification on its previously published tree.

[Review patch](evidence/action-replay-profile697/action-profile.patch) · [Evidence manifest](evidence/action-replay-profile697/archive-index.json) · [Packet verifier](evidence/action-replay-profile697/verify_packet.py) · [Production readiness assessment](readiness.md)
