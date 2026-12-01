# Operating the Core journal and Session

This runbook describes the implemented Linux library adapter and its host obligations. Whole-Core production certification, final release reproduction, device qualification and endpoint latency acceptance remain open in [the readiness ledger](../specs/038-core-production-readiness/readiness.md). The037 normalized proof and038 independent arithmetic model do not certify the complete runtime. The CLI does not automatically select this journal; applications embed the public Rust facade.

## Supported deployment and configuration

Use `behavior_engine::store::journal::JournalBackend` on Linux with cooperating processes and a local filesystem that supplies stable file locks, atomic same-directory rename, honest file synchronization and honest directory synchronization. Process-recovery tests ran on Linux x86_64/ext4. They do not establish power-loss behavior for other devices, mount options or filesystem configurations. Remote filesystems, bypass writers, hostile storage and changing lock inodes are outside this adapter's contract.

The host supplies an absolute, preexisting, private0700 root owned by its process account. Its complete ancestry and directory entry must already be durably established. Missing roots, symlink ancestry, parent traversal and unsafe access modes are refused. Keep ancestry, root, `writer.lock` and published entries stable and exclusive to the protocol. Open-time checks do not eliminate these continuing ownership premises. All cooperating processes must open the same physical root and lock inode; do not replace the root while any handle is live.

Configure the host with the admitted current module, the independently accepted genesis/origin, the complete expected head HistoryRef, required archived modules/migrations and the applicable evidence policy. Preserve the existing trusted-v2 versus structural legacy distinction. Origin/head references include store, state, position and record identity. Content equality alone does not identify the history or establish latest-head authority.

Use the locked workspace dependencies and the recorded Rust toolchain for reproducible validation. QA opt-level1 results are validation conditions, not production endpoint measurements. A production build/profile needs its own final source identity and complete cost/release evidence.

## Create, establish and continue

Open `JournalBackend` on the prepared root. `Store::create` publishes the exact genesis product; `Store::open` reconstructs an existing journal. Equivalent creation preserves the original lineage and later history. An empty directory is distinct from missing, partial or corrupt initialization; do not delete suspicious publications to make creation succeed.

Establish `Session::open` with independently expected full origin and head, an explicit origin program even for an empty prefix, and historical modules/migrations. Required legacy migration support must be supplied separately, keyed by the exact event hash. A supplied valid branch is not proof that it is the authoritative latest branch. The host controls that independent selection.

`Session::prepare` evaluates without publication. A prepared child is provisional. Add required authorization before the first Store attempt. For a recoverable action, assign an immutable host-local operation ID and call `commit_with_recovery`. IDs contain1–128 ASCII letters, digits, underscore or hyphen; they are not Core identities. Save the ID with the host request so restart can select the same operation. Reusing an ID for different material fails.

The support record crosses its persistence barrier before the dependent event. Successful publication then permits `deliver`, which writes the original invocation JSON without a newline and flushes the supplied sink. Flush acknowledges that sink attempt only. It does not promise device persistence of output or physical execution of commands. The public facade/restart example is exercised by [consumer/tests/session.rs](../consumer/tests/session.rs).

## Errors, uncertainty and delivery

| Observed result | Required response |
|---|---|
| Preparation refusal, denied action or read | Use `retain_observation` with an immutable operation ID and then `deliver_observation`. This creates no event or acceptance receipt. On uncertain support error, repeat retention with the same ID and original response. |
| Support write error | Treat its acknowledgement as uncertain. Repeat `commit_with_recovery` with the same ID and original prepared material. Ordinary commit/retry and replacement material stay blocked until support is durable. |
| Store attempt error | Keep the frozen original bundle/context. Use `retry_pending` in the same Session or checked recovery after restart. An error does not imply rollback. |
| Accepted event, failed write or flush | Acceptance remains known. Retry the identical response on a fresh message/sink; a failed sink may retain a partial prefix. Do not commit again to resend. |
| Accepted original followed by another writer | Recover/deliver the original accepted result. Its old parent cannot authorize continuation. Reestablish at an independently expected current head. |
| Corrupt/missing support, malformed publication or changed subject | Stop that operation and investigate the retained data. Never import an accepted/checked flag or fabricate a replacement event. |

After restart, open the same root and call `Session::recover` with the saved operation ID and independently expected prefix. Recovery rechecks complete semantics, historical inputs and the actual event. Exact accepted retry creates no second event. An unaccepted original can retry only at its unchanged parent and current program. Keep accepted receipts even if later reads fail.

Noncommitting `behavior.operation_recovery.v3` support omits the commit bundle and has no authorization context. Retention and checked recovery enter `ObservationUndelivered`; `confirmed()` stays absent and `deliver_observation` returns no commit receipt. IDs share the action recovery namespace. Ordinary preparation stays blocked until uncertain retention is resolved and original output is delivered. A failed sink may retain a prefix; retry using a fresh sink/message. Recovery still needs the explicit original or archived program, exact historical parent and full independently expected prefix. An allowed action cannot use this format. A live Session whose parent advanced remains quarantined after delivery; recovery at a separately established current head can deliver an old observation and then continue from that checked head. These guarantees cover InvocationRecords produced by decoded-request Session preparation and raw capability intents through `prepare_intent`. Intent context is supplied explicitly by the host; intent metadata remains in the exact response. Raw invocation documents are also supported through `prepare_document`. Formal source correspondence remains open.

New `behavior.operation_recovery.v2` support includes original program provenance and detached diagnostics. Before saving support or committing, capture reproduces the exact response/diagnostics against the actual admitted program. Recovery reuses an explicitly supplied admitted current, origin or archived program only when its complete serialized source matches retained provenance byte-for-byte; semantic identity alone is insufficient. Otherwise it admits the retained wire program under the unchanged parser limits. It still binds subject/profile/schema, reproduces original observations/diagnostics and checks actual historical Store evidence. Deep builder programs can therefore recover with a freshly rebuilt exact source object even when their wire nesting exceeds parser limits. Retain the original builder inputs/program source with backups; without an exact admitted source such a deep record is refused safely. If source locations move, explicitly supply the original admitted source in the historical module catalog to restore original diagnostics. These data remain under the disclosed immutable host-storage premise; they add no new cryptographic authority. v1 support remains readable for semantic recovery, but lacks original provenance. Its recomputed diagnostics use the supplied module and cannot establish the original source locations. No old Core/history/command identity is rewritten.

## Files, capacity and retention

`journal-00000000000000000000.json` contains initialization. Later `journal-{position:020}.json` files contain contiguous complete transitions. `operation-{id}.json` retains original recovery support. `writer.lock` is the stable protocol lock. Unique private staging files are provisional and ignored after interruption; they are not accepted operations.

Each encoded publication/support entry is limited to32MiB. Cold open validates the inventory and rebuilds the in-memory indexes; its work and resident history grow with retained history. There is no bounded-history-memory or constant-time cold-start claim. Monitor storage, inode count, memory and backup duration, and provision headroom for the complete next support record, publication and staging files. Core does not supply a universal disk/memory sizing formula or a measured millisecond guarantee here.

Retain every authoritative journal entry, operation record still needed by a request, original/current/archived programs, migrations, policy material and required external evidence. Recovery support must outlive its accepted dependent event. No journal compaction or operation garbage-collection protocol is qualified by this implementation. Do not delete records based only on current state equality, response delivery or elapsed time. Command occurrence identities and the history-backed outbox survive retries; the host executor still needs its existing delivery/idempotency policy. Core does not promise physical exactly-once command execution.

To inspect or reclaim orphan staging, first stop every writer and reader and close all handles. Preserve unique suspicious material and capture an inventory before any operator-directed cleanup. Never remove published journal/support files or replace the lock inode as a space-recovery shortcut. Research parameter artifacts and retained proof evidence are not production cache targets.

## Backup, restore and incident procedure

1. Quiesce all cooperating processes and close handles, or use a separately qualified consistent filesystem snapshot procedure. An unsynchronized copy during writes is not a qualified backup.
2. Capture the complete root, permissions, all authoritative/support files and independently retained full origin/head references. Include archived modules, migrations, policies and external legacy evidence. Preserve the disclosed durability and access properties of the destination.
3. Restore into a separately prepared private root with stable ancestry. Verify inventory/content and ownership before opening. Do not combine branches or fill missing positions with guessed data.
4. Open through `JournalBackend`/`Store`, then independently establish the expected prefix with `Session`. Recover outstanding operation IDs and compare accepted histories. A successful replay of one backup does not prove it is the latest branch; resolve that through the host's independent authority.
5. On uncertainty, preserve both the original request/support and actual journal. Reconcile the exact original through Store idempotency. Do not manually advance a head, edit an event or silently downgrade required governance.

Physical/device qualification must exercise the chosen filesystem, mount and storage stack under its claimed interruption model. The retained process exits and injected acknowledgement errors supplement this qualification; they cannot replace it.

## Release validation

Run the unchanged `scripts/gates.sh` on the exact release source, including the external consumer, boundary and public-surface checks. Also require source-bound correspondence/control checks, repository/recovery scenarios, a fresh owned reproduction and complete endpoint/lifecycle measurements from the readiness specification. Preserve failed or quota-stopped receipts. A scoped test pass, independent model proof or this runbook alone is not release approval. Deployment and merging to main are separate host decisions.

## Original migration responses

Consume an established Session with `prepare_migration(target, migration, time)`. The opaque `MigrationSession` retains the exact Core migration outcome. For successful preparation use `commit_with_recovery(id)`; for a semantic refusal use `retain_observation(id)`. The optional `MigrationRecoveryBackend` stores `behavior.migration_operation_recovery.v1` in the same immutable operation-ID namespace as action/read support; reusing an ID for another operation kind is an error. Existing recovery formats are unchanged.

After reopening the journal, use `MigrationSession::recover` with the independently expected complete origin/head and historical program/migration packages. Recovery reproduces the original outcome and compares the complete actual event before issuing a committed receipt. Its content checksum detects damage; it does not authenticate a rewritten record or replace the immutable host-storage premise. An unaccepted original can publish only at its unchanged original parent.

`deliver` for an accepted migration, or `deliver_observation` for a refusal, writes canonical migration CLI JSON followed by one newline and flushes the sink. A refusal creates no event or committed receipt. Sink failure retains the original response for another delivery attempt. After successful delivery, `into_session` requires the exact current program, including source metadata. An old accepted response may remain deliverable after a later writer, but it does not grant continuation authority at an obsolete head. Process-exit tests cover both publication stages and both history formats under the filesystem/device premises above; they do not simulate device power loss.
