# Research — production gap audit (2026-11-29)

Method: two read-only source audits (production_semantics_audit and production_storage_audit), no builds or protected artifact access. This document records inspected behavior, not newly passing tests.

## Decisions and evidence

1. **Whole supported language**. Fresh admission accepts IR0.4–0.8 (`behavior-core/src/wire.rs`). `semantic/{types,expr,module}.rs` includes bounded numerics, options, nominals, references, relational folds/set algebra, lifecycle effects and reads; migrations are separate admitted documents. `eval.rs` owns exact incoming/child rule ordering. Therefore normalized037 finish cannot simply replace production evaluation. Preserve complete request normalization (`invocation.rs`) and numeric overflow/rounding (`decimal.rs`, `exact.rs`).
2. **Use existing evidence seam, without overstating it**. `governance/semantic_proof.rs`, `trusted.rs` and envelope subject validation already bind canonical program/complete obligation inventory. They do not establish the native interpreter/SMT/Lean relation by themselves. Q1–Q6 and P1–P8 stay distinct.
3. **Reuse Store protocol**. `store.rs` has private ValidatedSnapshot bound to history/schema/program/profile, provisional Pending, and only carries a child after CAS Applied. Lost-ack retry checks original complete identity. Preserve these behaviors rather than reimplementing a new commit engine.
4. **Supported durability is missing**. `memory.rs` explicitly excludes crash durability. `consumer/tests/support/durable_backend.rs` provides cooperating Linux locks and file sync→rename→directory sync, but is test-only and rewrites/reparses the complete store. Promote only after complete argument validation, durable root establishment, failure evidence and scaling work; do not label the test host performant production storage.
5. **Startup assurance must be explicit**. Store::open is structural, and current_history checks a local endpoint, not a semantic prefix. Existing replay/replay_behavior_with can underpin establishment from independently expected origin and full HistoryRef. Valid supplied history is not an authoritative latest-head proof.
6. **Commands are bags**. `commands.rs` canonicalizes by intent hash/bytes while retaining duplicates. Store occurrence identity includes store, commit record hash, intent hash and per-intent multiplicity index; stream order is not physical execution order. Preserve this under LegacySync despite imprecise ordered-command wording in earlier architecture.
7. **Physical output defect**. CLI emit and final flush currently ignore failures. Add red tests and propagate output failure; a committed event remains committed and recoverable if output fails.
8. **Boundary gate hazard**. The tracked-file boundary scan stats every eligible file before grep's binary exclusion, including protected historical artifacts. Skip only protected historical artifact path components at the metadata-selection stage, before any stat/open; retain source checks and add an access-trap regression.

## Existing validation to reuse

Store resulting_state_commit_faults, creation_recovery, history_integrity, command_occurrences and consumer store_creation/crash_recovery/command_crash_recovery/durable_commands. Their definitions exist;038 must rerun applicable checks. Process-exit tests do not demonstrate device/power-loss guarantees.

## Alternatives

Replacing everything at once discards tested behavior and compounds proof work. A finish-only opt-in route leaves most product requirements unbuilt. Selecting CompactNext or trusted checkpoints would alter the user's contract. Selected approach: incrementally close actual production seams, preserving the existing contract and an honest open readiness matrix throughout.

## Session source research follow-up

The actual public export_seed_at checks exact history, schema, complete Behavior validity, canonical values/lifetimes and recomputed StateId, retaining private checked facts. Genesis does not bind a Behavior program, so establishment checks an independently selected origin program even for an empty prefix. Historical reproduction binds actual module identity, not only caller-supplied map keys.

Legacy action replay does not itself perform complete structural evidence policy checks. Legacy migration records deliberately omit complete legacy Evidence, retaining authorization hash and optional verification summary; adding evidence would reject/change their format. The stronger Session audit therefore uses actual legacy checkers plus optional externally retained packages keyed by exact event hash, explicitly reporting unavailable required support. V1 stays structural and v2 stays authenticated; ordinary replay behavior and old identities are unchanged.

Source seams: store.rs export_seed_at/validated_versions, check_evidence, migration_evidence; replay.rs replay_behavior_with/validate_archived_event; documents.rs CommitBundle::with_trusted_evidence and legacy MigrationBundle hashing restrictions.

## Durable action response increment

Selected prepublication support plus exact existing event reconciliation. A separate RecoveryBackend capability avoids changing Backend or Core event identities. The engine retains original response/bundle/context under an immutable host operation ID before invoking Store, then resolves uncertain acceptance against actual history. A persisted boolean is unnecessary. Store replay and original bundle comparison remain required after deserialization.

The performed orphan control found a real partial-storage bug in the new support namespace: operations without genesis were treated as absence. Opening now rejects this state without rewriting it. The native controls also distinguish support-publication faults from transition-publication faults; a deliberate inactive target selector failed before activation.

This increment remains the action InvocationRecord adapter. Full observation diagnostics/provenance, reads/refusals, migrations, admission/source proof and complete performance are open; do not extend its guarantee by inference.

## Inventory and independent-semantic prerequisites

The source/schema inventory now uses the already locked syn parser instead of a handwritten approximation of Rust syntax. It catalogs data constructors/fields, associated types/constants, function signatures and diagnostic/tag literal sites with actual locations, and retains complete JSON schema documents plus object pointers/keywords. The inventory is not a compiled call-closure proof; external primitive/native refinements are still required.

Current exact arithmetic follows004;003's older rounded division table is historical, though its six rescale modes remain. Actual MAX_BITS is511 and is checked from source, so loose512-bit wording cannot enlarge the native domain. Module decoder dispatch establishes fresh0.4–0.8 acceptance, rather than the set of retained schemas/constants. Canonical command multisets from013 govern despite older ordered-command wording. These distinctions are explicit inputs to the still-open generic model/correspondence work.
