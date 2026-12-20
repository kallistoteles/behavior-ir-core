# Migration restart on the frozen candidate

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4` and
tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. The strict compiler
capture of `MigrationSession::recover` matches the released Rust source.
[Release candidate](release-candidate.md) · [Migration Session protocol](release-migration-session.md)

| Recovery route | Checked result |
| --- | --- |
| Published migration | Reproduce the original migration bytes and candidate at the full historical parent. Match the archived event's evidence, context, committed-on state and previous record. Pass the original inputs to Store and recognize acceptance only after Store reports that the original event already exists. |
| Unpublished migration | With the successor absent, require the exact original current parent and source program. Restore the original candidate and operation ID in a frozen, quarantined Session. The restart call makes no Store commit attempt. |
| Refusal | Restore the original response and parent as an undelivered observation. The path requires no commit authorization and makes no Store commit attempt. |

The compiler-derived checker covered 132 abstract normal exits and rejected
seven bypassed guards. It checks argument identity, branch requirements and
the returned Session at named boundaries. Aeneas stopped at a Rust callable
type, so the replay uses the strict capture directly.

Six separate producer processes exercised accepted, pending and refused
migrations under legacy and trusted-none policies using the exact candidate
libraries. The producer exited without Rust destructors after the observed
boundary. For the pending cases, the harness returned an acknowledgement error
after the real Journal saved support and before any event was published.
Eight fresh recovery processes reproduced the original canonical response
bytes. Published migrations and refusals left the Journal files byte-identical.
The pending cases each added one event. Opening each pending case again in a
third process preserved the resulting files and response bytes.

The native checks ran on guest ext4. The typed Store, record validation,
Core replay, Rust library and OS behavior are explicit boundaries of the
compiler check. Complete P4 composition, the remaining P1–P8 obligations
and deployment qualification remain open.

Unpack the [replay archive](evidence/release-migration-restart/migration-restart-evidence.tar.xz)
and run `python3 -B migration-restart-scoped/check_restart_controls.py`.
Compare its output with `migration-restart-scoped/migration-restart-checks.json`.
The [evidence index](evidence/release-migration-restart/migration-restart-evidence.json)
also binds the native probe source, fixtures, journal file digests and response
receipts.
