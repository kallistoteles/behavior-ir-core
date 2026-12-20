# Origin-to-endpoint replay on the frozen Core candidate

The checks bind the compiled Rust replay paths to source
`42003d56d72d38ef83177634b52a956372626cd4` and tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010`.

| Path | Checked property |
| --- | --- |
| Range validation | The compiled walk starts at position zero under one captured head. It checks each position, the full parent state, the previous record identity and the resulting position. It validates the archived record before advancing and requires the complete reconstructed endpoint and both requested state references to match. |
| Data and behavior reports | Successful data replay requires range validation and the exact reconstructed state. Behavior replay can work through a deferred data failure to locate a refusal. It can return success only after successful data replay and after exhausting the behavior walk. The action path checks the archived evaluation, observed facts, replay on recorded facts, reads and writes. The migration path requires the archived migration replay to succeed. |
| Legacy Session evidence | The audit consumes the validated transition range. Action evidence is checked against its bundle. Migration evidence is located under the exact record identity and checked against the exact migration and parent. The compiled checks require the original verification summary and authorization reference. |

The five compiler routes contain 1,458 reachable normal blocks. Nine changes
to the captured control flow were rejected, including a skipped link, a false
success after data failure, and acceptance of changed legacy evidence summaries.

Across eight native suites, 139 tests passed. Three existing stress tests
retained their ignored status.

Four Lean statements passed fresh kernel replay, with independently checked
types and eight examples. The model establishes exact chain construction,
the link between interval length and final position, and the requirement for
both data and behavior success. An empty prefix requires the same complete
endpoint. In the equal-state example, a different record identity is refused.

The native checks keep the canonical record and archive operations, exact
backend reads, standard iterator and equality behavior, data reconstruction,
and semantic evaluation as named dependencies. The Lean results establish
the prefix invariant under the modeled operations. The exact Rust-to-model
relation for the remaining semantic and data operations is still part of P7.
[Whole-Core correspondence](contracts/correspondence.md) · [Session establishment](release-session-protocol.md)

The [evidence archive](evidence/release-prefix-replay/prefix-replay-evidence.tar.xz)
includes the exact compiler excerpts, offline checker, Lean proof, and native
test receipts. Extract it and run `python3 -B native/verify_prefix.py`. The
[evidence index](evidence/release-prefix-replay/prefix-replay-evidence.json)
records the source bindings and the Lean version for the kernel replay.
