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
