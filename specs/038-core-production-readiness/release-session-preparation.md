# Session preparation and authorization checks

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4`
and tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. It is the same release
candidate used for the Session publication, receipt and latency checks.
[Session publication and receipt checks](release-session-chain.md) · [Release candidate](release-candidate.md)

| Phase | Checked result |
| --- | --- |
| Begin preparation | Only a ready Session checks the exact-current boundary and takes the established parent. A failed check propagates its original error. |
| Finish preparation | A successful invocation rechecks the head before installing its original observation. The candidate must match the parent's evaluated state. A current-format bundle also requires the full evaluated history reference. A successful action installs fresh pending material, and a read or refusal retains the original observation and parent without pending authority. |
| Attach authorization | Session must be prepared and the pending action must still be mutable. A successful attachment installs the returned bundle and the supplied context. A refused binding, frozen action or invalid status leaves existing pending material unchanged. |
| Public preparation | Decoded requests, raw documents and capability intents go through the shared entry and finishing steps. Each wrapper forwards the exact parent state and its own request arguments to Store. The intent wrapper forwards the supplied context. |

A fresh kernel accepted seven normal-return statements covering 88 cases from
the strict Rust IR. A separate kernel replay checked three universal equations
for the extracted public wrappers. Three altered preparation guards and two
incorrect public forwarding equations were rejected, along with substituted
proofs in both replays. The candidate's 126 previously checked native Session,
replay, migration and journal tests are included with the evidence.

The private method translation reaches Aeneas's borrow-cycle limit. Its results
use the bounded reader over captured normal-return Rust IR. The public wrapper
mount retains the three emitted wrapper definitions and the state-reference
projection. It uses the established JSON map model, qualifies the Session field
types that the `store` field shadows, and omits unrelated backend defaults from
the function module. The direct wrapper proof retains the extracted borrow
continuations and names the opaque entry, finishing and Store calls explicitly.

Full P4 still requires establishment, recovery, delivery and the remaining
Store and library refinements. These checks cover the Session's authorization
attachment rules. The binding policy and trusted-evidence validation remain at
their existing Store boundary.

The [recovery support checks](release-session-recovery.md) continue this evidence through original-ID retention and the acknowledgement gate on the same release source.

The [evidence index](evidence/release-session-preparation/session-preparation-evidence.json)
binds the [replay archive](evidence/release-session-preparation/session-preparation-evidence.tar.xz)
to the captured source and proofs. Run `reproduce_preparation.py` in the archive
with Lean 4.36.0-rc2 and the matching compiled Aeneas library on its search path.
