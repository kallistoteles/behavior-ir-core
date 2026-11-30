# Checkpoint003 — journal publication and recovery

The Linux/local-filesystem journal now implements atomic creation and per-transition publication, sharing the existing complete commit-product checker with Memory. It serializes cooperating writers, retains immutable original history, reconstructs indexes on cold open and incrementally refreshes resident indexes. A public consumer can commit/deliver through Session, reopen the journal and establish the independently expected exact prefix.

The source-bound integrated run passed192 tests:90 active Store unit tests,100 selected integration tests and2 external consumer tests. Five preexisting unit ignores remain. Checks also passed Store all-target and consumer Clippy with warnings denied, workspace/changed-consumer formatting and the145-item public surface. Sixteen real process exits and four injected operational errors exercise before/after publication recovery. Actual racing writers publish one complete event; malformed argument products publish nothing.

[Results and retained failures](evidence/journal-001.json) bind exact source files, runner and QA profile. The environment was Linux x86_64/ext4. Neither these QA durations nor crash controls establish endpoint latency or power-loss qualification. [The adapter contract](contracts/journal.md) states the private established-root and physical synchronization premises.

The production goal remains active. Full durable invocation result/support, whole observation reconstruction, actual-source proof composition, final complete canonical gates, performance and release qualification remain open. No trust/finality contract or protected historical artifacts were changed. No further storage deletion was needed for this increment.
