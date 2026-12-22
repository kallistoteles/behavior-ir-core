# Core038 source and schema inventory

## Exact v0.17.0 preview inventory and execution coverage

The preview at `57a6f053087b26e554daf79c4617479dbc2022bc` retains all
71 cataloged source files, 19 schemas and 56 linked test files byte
for byte. The pinned source scanner reproduced every catalog entry.
The default host and reproducible Linux musl builds list the same
70 Rust sources and eight embedded test fixtures. The remaining
cataloged Rust file belongs to optional validation instrumentation.
The 30 historical contract links retain their prior provenance.

An optimized instrumented build of the preview matched 433 public CLI
cases and 1,139 checked language cases. The CLI comparison retained
122 follow-up replays and two side records. The engine-information
response contains the expected v0.17.0 label. Its other bytes
match the earlier release. For each corpus, separately collected case-entry
counts sum to the merged LLVM counts.

The public cases reached 997 of
2016 cataloged callables with unambiguous
source links, including 48 in
`invocation.rs` and 9 in
`invocation/replay.rs`. The archive identifies each of the
1019 entries with no such public-case
link. The instrumented downstream suite passed all
143 tests, mapping 69 source
files and recording positive function counts in
66. Coverage was exported separately
for each native test executable because LLVM reported mismatched
counters when combining them. Those results complement
the per-case CLI records for native Session, reuse and Journal paths.

A callable entry identifies execution within a case. T016 and T047 still require complete
per-construct outcomes, Safety comparisons and source correspondence.
The historical inventories and 65 ms release criterion remain in force.

[Preview catalog](coverage-release-preview.json.gz) · [Compiler inputs, case links and native verification](evidence/release-integration-preview-execution-coverage/manifest.json)

## Earlier frozen release candidate

The earlier catalog binds the exact measured release tree to 71 Rust source files,
19 schemas, and 15 semantic and interface families. The optimized default
build's 70 Core, Store and Verify source paths all match. The accompanying
comparison binds 433 complete public CLI cases to the same candidate.
[Earlier catalog](https://github.com/kallistoteles/behavior-ir-core/blob/5f00c796c252ff1fbb87818e8d31343ad3f8d176/specs/038-core-production-readiness/coverage-release-candidate.json.gz) · [Conformance evidence](release-conformance.md)

That catalog contains the corrected `record.rs` binding and
the refreshed declarations from the archived reproduction. Rechecking
against source `5d4e3c5a577e` matched all 71 Rust files and 19 schemas.
[Compiler-wide change audit](release-conformance.md#compiler-wide-impact-of-the-archived-replay-correction)

The release audit checked 71 source files,
19 schemas and 56 linked Rust paths from
the release catalog against the restored selected package. This includes
both invocation source files. The catalog also records
30 references to research specifications.
Per-construct outcomes and applicable source correspondence remain open.
[Current audit](readiness.md#reproduce-the-decision-inputs)

## Selected source inventory

The current catalog was regenerated from selected source
`3c5e126609f2c3785505667619fb3a4cffbfa5df`. The pinned Rust scanner parsed
all 71 files and located 2,016 callable declarations. The source and
declaration locations changed only in `behavior-store/src/memory.rs`.
All 19 schema and 56 linked Rust file bindings matched the previous
catalog. The 30 research contract links retain their prior provenance.
[Selected inventory](coverage-release-candidate.json.gz) · [Selected source and consumer record](evidence/release-selected-consumer/selected-consumer.tar.xz)

## Public callable coverage on the selected source

The exact selected package and its instrumented build matched all 433
archived public cases, 122 generated replays, and two side records. In
total, 1,112 exact output streams matched. The profile of each case
includes its follow-up replay when present. Positive entry counts bind
these cases to 1,035 compiled symbols at 997 distinct callable
declarations across 42 files. The links include 48 declarations in
`invocation.rs` and nine in `invocation/replay.rs`. The individual counts
sum to the merged coverage report.

The verifier rejects an altered original result and a changed case entry
count. The callable links document execution and exact external case
results. Branch coverage, complete per-construct outcomes and
applicable source proofs remain open under T016 and T047.

[Callable and case records](evidence/release-selected-execution-coverage/public-coverage.tar.xz) · [Artifact manifest](evidence/release-selected-execution-coverage/manifest.json)

## Native execution coverage on the selected source

The instrumented selected-source workspace suite passed 1,798 tests,
and its external consumer suite passed 143. The selected coverage
exports map 69 cataloged source files in the workspace suite, 33 in
the separately collected Core unit suite, and 69 in the external
consumer suite. The 433 frozen public cases retain their exact
output comparison.

The archive retains per-file and per-family metrics for each run,
with the native and public evidence still bound to the selected source
and catalog. Complete observable comparisons and corresponding source
proofs for every construct remain required by T016 and T047.

[Selected native coverage archive](evidence/release-selected-native-coverage/native-coverage.tar.xz) · [Artifact manifest](evidence/release-selected-native-coverage/manifest.json)

## Execution coverage of the frozen candidate

The instrumented build reproduced all 433 original CLI cases, 122
follow-up replays and 2 host records. Each result
also matched the exact shipped-candidate bytes. The separately
instrumented workspace and consumer runs passed 1798
and 143 tests respectively.

LLVM mapped 69 of the inventoried Rust files in
the public corpus, 69 in the wider workspace export,
33 in the separate Core unit export, and
69 in the external consumer suite. Separating the Core
unit export resolved LLVM's counter mismatch in the joint export.
The public corpus recorded zero executed regions in 27 mapped
files. The native suites exercise Session, publication and history
routes outside that CLI corpus. The result lists per-file coverage and
which files were unmapped or unexecuted for each of the 15 families.

The counters record execution. The per-construct original observations
and whole-source correspondence of T016 and T047 remain open.
[Reproduction archive](evidence/release-execution-coverage/execution-coverage.tar.xz) · [Artifact manifest](evidence/release-execution-coverage/execution-coverage.json)

## Earlier merged runtime and tested combined tree

The source scan of merged runtime 395c6fc2296c reproduces the previous PR 46 catalog. The combined tree b760632c3e56 was separately scanned against the same pinned generator. Its two changed catalog source bindings are the Journal implementation and integration test. The syntax and schema catalog carries no whole-Core certification. [Stage 206 evidence](evidence/release-audit206/archive-index.json) · [Readiness audit](status-206-current-release-audit.md)

## PR 46 release-candidate inventory

The catalog covers 71 Rust source files, 19 schemas and 15 semantic and interface families at commit `12f26d89817208b801660a1cfc5b6e6d84981f7b`. A fresh scan verified 180 pinned inputs and included the source and regression from the exact Session recovery fix. The two invocation replay source identities are recorded individually. [Candidate catalog](https://github.com/kallistoteles/behavior-ir-core/blob/a420c3b35563d82c8dfc8e4291f610ed9baeb130/specs/038-core-production-readiness/coverage-release-candidate.json.gz) · [Verification receipt](evidence/session-source202/coverage-release-candidate.json) · [Exact source](https://github.com/kallistoteles/behavior-ir-core/tree/12f26d89817208b801660a1cfc5b6e6d84981f7b)

The catalog records source declarations and schema structure. Per-construct outcome comparisons, Safety evidence and P1–P8 correspondence remain open under T016 and T047. [Correspondence requirements](contracts/correspondence.md)

## Research-branch inventory

This catalogs current syntax and schema. It does not certify execution or establish per-construct test coverage. All native correspondence roots P1–P8 remain open. Test links are candidate regression evidence.

The complete machine catalog is [coverage.json](coverage.json.gz). See [correspondence obligations](contracts/correspondence.md).

| Captured surface | Count |
|---|---:|
| rust_source_files | 71 |
| schemas | 19 |
| declarations | 601 |
| enums | 100 |
| variants | 433 |
| fields | 1737 |
| callables | 1828 |
| uppercase_literal_sites | 774 |
| schema_sites | 4454 |
| families | 15 |

## Semantic and interface families

| Family | Required roots | Candidate test suites |
|---|---|---|
| admission | P1 — open | [admission.rs](../../crates/behavior-core/tests/admission.rs), [versions.rs](../../crates/behavior-core/tests/versions.rs), [builder.rs](../../crates/behavior-core/tests/builder.rs) |
| typed-values | P1, P2 — open | [typing_cases.rs](../../crates/behavior-core/tests/typing_cases.rs), [hash_vectors.rs](../../crates/behavior-core/tests/hash_vectors.rs) |
| numeric | P1, P2 — open | [exact.rs](../../crates/behavior-core/tests/exact.rs), [exact_bound_fuzz.rs](../../crates/behavior-core/tests/exact_bound_fuzz.rs), [decimal_exact.rs](../../crates/behavior-core/tests/decimal_exact.rs), [bounds.rs](../../crates/behavior-core/tests/bounds.rs) |
| reference-evaluation | P2 — open | [evaluate.rs](../../crates/behavior-core/tests/evaluate.rs), [resulting_state_order.rs](../../crates/behavior-core/tests/resulting_state_order.rs), [queries.rs](../../crates/behavior-core/tests/queries.rs), [result_state_queries.rs](../../crates/behavior-core/tests/result_state_queries.rs) |
| lifecycle-and-validity | P2, P3 — open | [lifecycle_create.rs](../../crates/behavior-core/tests/lifecycle_create.rs), [lifecycle_remove.rs](../../crates/behavior-core/tests/lifecycle_remove.rs), [references.rs](../../crates/behavior-core/tests/references.rs), [resulting_state_validity.rs](../../crates/behavior-core/tests/resulting_state_validity.rs) |
| invocation | P1, P2, P6, P7 — open | [invocation_conformance.rs](../../crates/behavior-core/tests/invocation_conformance.rs), [invocation_documents.rs](../../crates/behavior-core/tests/invocation_documents.rs), [invocation_replay.rs](../../crates/behavior-core/tests/invocation_replay.rs), [invocation_recovery.rs](../../crates/behavior-core/tests/invocation_recovery.rs), [workload_tests.rs](../../crates/behavior-store/src/store/incremental/workload_tests.rs), [ld8_fixture.rs](../../crates/behavior-store/tests/support/ld8_fixture.rs), [session_documents.rs](../../crates/behavior-store/tests/session_documents.rs), [session.rs](../../consumer/tests/session.rs) |
| reads | P1, P2, P6, P7 — open | [read_eval.rs](../../crates/behavior-core/tests/read_eval.rs), [read_replay_integrity.rs](../../crates/behavior-core/tests/read_replay_integrity.rs), [read_admission.rs](../../crates/behavior-core/tests/read_admission.rs) |
| migrations | P1, P2, P6, P7 — open | [migration_admission.rs](../../crates/behavior-core/tests/migration_admission.rs), [migration_apply.rs](../../crates/behavior-core/tests/migration_apply.rs), [prepared_migration_parent.rs](../../crates/behavior-store/tests/prepared_migration_parent.rs), [migration_response.rs](../../crates/behavior-store/tests/migration_response.rs), [session.rs](../../consumer/tests/session.rs) |
| commands | P1, P2, P6, P7 — open | [command_evaluation.rs](../../crates/behavior-core/tests/command_evaluation.rs), [command_identity.rs](../../crates/behavior-core/tests/command_identity.rs), [command_replay.rs](../../crates/behavior-core/tests/command_replay.rs), [session_protocol.rs](../../crates/behavior-store/tests/session_protocol.rs) |
| identities-and-observations | P1, P6, P7 — open | [record_validation.rs](../../crates/behavior-core/tests/record_validation.rs), [canonical.rs](../../crates/behavior-core/tests/canonical.rs), [hash_properties.rs](../../crates/behavior-core/tests/hash_properties.rs), [serialize.rs](../../crates/behavior-core/tests/serialize.rs), [source_location_portability.rs](../../crates/behavior-core/tests/source_location_portability.rs), [history_identity_reuse.rs](../../crates/behavior-store/tests/history_identity_reuse.rs), [workload_tests.rs](../../crates/behavior-store/src/store/incremental/workload_tests.rs), [prepared_tests.rs](../../crates/behavior-core/src/eval/prepared_tests.rs) |
| reuse | P3 — open | [resulting_state_metamorphic.rs](../../crates/behavior-core/tests/resulting_state_metamorphic.rs), [resulting_state_commit_faults.rs](../../crates/behavior-store/tests/resulting_state_commit_faults.rs), [history_identity_reuse.rs](../../crates/behavior-store/tests/history_identity_reuse.rs), [workload_tests.rs](../../crates/behavior-store/src/store/incremental/workload_tests.rs), [prepared_tests.rs](../../crates/behavior-core/src/eval/prepared_tests.rs) |
| session-and-publication | P4, P5, P6, P8 — open | [session_protocol.rs](../../crates/behavior-store/tests/session_protocol.rs), [journal_backend.rs](../../crates/behavior-store/tests/journal_backend.rs), [creation_contract.rs](../../crates/behavior-store/tests/creation_contract.rs), [creation_recovery.rs](../../crates/behavior-store/tests/creation_recovery.rs), [session.rs](../../consumer/tests/session.rs), [session_documents.rs](../../crates/behavior-store/tests/session_documents.rs), [prepared_migration_parent.rs](../../crates/behavior-store/tests/prepared_migration_parent.rs), [cli_delivery.rs](../../crates/behavior-cli/tests/cli_delivery.rs), [migration_response.rs](../../crates/behavior-store/tests/migration_response.rs), [journal.rs](../../crates/behavior-store/src/journal.rs) |
| history-replay | P7 — open | [history_integrity.rs](../../crates/behavior-store/tests/history_integrity.rs), [replay_evidence_authority.rs](../../crates/behavior-core/tests/replay_evidence_authority.rs), [history_identity_reuse.rs](../../crates/behavior-store/tests/history_identity_reuse.rs) |
| governance-and-program-evidence | P1, P2, P4, P7 — open | [trusted_governance.rs](../../crates/behavior-store/tests/trusted_governance.rs), [strict_bundle_evidence.rs](../../crates/behavior-store/tests/strict_bundle_evidence.rs) |
| public-and-support-interfaces | P1, P8 — open | [builder.rs](../../crates/behavior-core/tests/builder.rs), [pretty_roundtrip.rs](../../crates/behavior-core/tests/pretty_roundtrip.rs), [conformance.rs](../../crates/behavior-store/tests/conformance.rs) |

## Enum constructors

Every variant and its complete field structure appears in the machine catalog. The39 previously reviewed variant lists remain independently checked. This syntax union includes implementation/protocol types and is not the compiled semantic closure.

| Type | Actual source | Variants |
|---|---|---|
| `ProjectionSource` | [admit/hash.rs:594](../../crates/behavior-core/src/admit/hash.rs#L594) | `Query`, `Param` |
| `ProjectionItem` | [admit/hash.rs:600](../../crates/behavior-core/src/admit/hash.rs#L600) | `Field`, `Derived` |
| `ReadBodyHash` | [admit/hash.rs:625](../../crates/behavior-core/src/admit/hash.rs#L625) | `Value`, `Projection` |
| `MigrationField` | [admit/hash.rs:664](../../crates/behavior-core/src/admit/hash.rs#L664) | `Copy`, `Expr` |
| `ParamSite` | [admit/resolve.rs:542](../../crates/behavior-core/src/admit/resolve.rs#L542) | `Derived`, `Action`, `CreatingAction`, `Read` |
| `ScopeSite` | [builder.rs:57](../../crates/behavior-core/src/builder.rs#L57) | `Derived`, `Action`, `Closed`, `Read` |
| `CanonicalError` | [canonical.rs:9](../../crates/behavior-core/src/canonical.rs#L9) | `Float`, `Serialize` |
| `Descriptor` | [commands.rs:377](../../crates/behavior-core/src/commands.rs#L377) | `Bool`, `Int`, `Decimal`, `String`, `Enum`, `Nominal`, `Id`, `Option` |
| `NumError` | [decimal.rs:14](../../crates/behavior-core/src/decimal.rs#L14) | `Overflow`, `DivisionByZero`, `Invalid`, `ExactBound`, `NotRepresentable` |
| `Phase` | [eval.rs:96](../../crates/behavior-core/src/eval.rs#L96) | `S`, `SPrime` |
| `ActionExecution` | [eval.rs:287](../../crates/behavior-core/src/eval.rs#L287) | `Current`, `Archived` |
| `IndexPlan` | [eval.rs:2261](../../crates/behavior-core/src/eval.rs#L2261) | `Eq`, `Union` |
| `Rounding` | [exact.rs:20](../../crates/behavior-core/src/exact.rs#L20) | `HalfEven`, `HalfUp`, `Down`, `Up`, `Floor`, `Ceiling` |
| `TransportError` | [invocation.rs:41](../../crates/behavior-core/src/invocation.rs#L41) | `Json`, `Canonical` |
| `ReplayEvidenceRequest` | [invocation/replay.rs:9](../../crates/behavior-core/src/invocation/replay.rs#L9) | `Entity`, `Existence`, `IdentityUse`, `Incoming`, `Universe` |
| `ReplayEvidenceAnswer` | [invocation/replay.rs:19](../../crates/behavior-core/src/invocation/replay.rs#L19) | `Entity`, `Boolean`, `Incoming`, `Universe` |
| `Claim` | [invocation/replay.rs:82](../../crates/behavior-core/src/invocation/replay.rs#L82) | `Value`, `Existence`, `Used`, `Incoming`, `Universe`, `Field`, `Query` |
| `FieldSource` | [migration/mod.rs:74](../../crates/behavior-core/src/migration/mod.rs#L74) | `Copy`, `Expr` |
| `WFieldSpec` | [migration/wire.rs:32](../../crates/behavior-core/src/migration/wire.rs#L32) | `Expr`, `Copy` |
| `ReadSource` | [read.rs:39](../../crates/behavior-core/src/read.rs#L39) | `Declared`, `AdHoc` |
| `RecordedReadKind` | [read.rs:143](../../crates/behavior-core/src/read.rs#L143) | `HistoricalV1`, `CurrentV2` |
| `ReplayError` | [record.rs:196](../../crates/behavior-core/src/record.rs#L196) | `InvalidRecord`, `ModuleMismatch`, `ModuleRepresentationMismatch`, `Canonical`, `Invocation`, `ReadJson`, `BindingFacts`, `ReadDefinition`, `Facts`, `Decision`, `EntityValue`, `QueryClaim`, `Evidence`, `ReadProfile` |
| `Reproduced` | [record.rs:424](../../crates/behavior-core/src/record.rs#L424) | `Ordinary`, `Checked` |
| `RecordExecution` | [record.rs:535](../../crates/behavior-core/src/record.rs#L535) | `Current`, `Archived` |
| `ObligationKind` | [record.rs:805](../../crates/behavior-core/src/record.rs#L805) | `Invariant`, `Constraint` |
| `ChildObligation` | [record.rs:812](../../crates/behavior-core/src/record.rs#L812) | `Declared`, `SynthesizedReference` |
| `ExprKind` | [semantic/expr.rs:8](../../crates/behavior-core/src/semantic/expr.rs#L8) | `Lit`, `Field`, `Param`, `DerivedRef`, `Cmp`, `Arith`, `And`, `Or`, `Not`, `In`, `IsNone`, `IsSome`, `ValueOr`, `Some`, `ToDecimal`, `Wrap`, `Unwrap`, `Rescale`, `Exists`, `Referenced`, `Count`, `Fold`, `StrictUnwrap`, `EnumMap` |
| `FoldOp` | [semantic/expr.rs:74](../../crates/behavior-core/src/semantic/expr.rs#L74) | `Any`, `All`, `Sum`, `Min`, `Max`, `Unique` |
| `SetOp` | [semantic/expr.rs:98](../../crates/behavior-core/src/semantic/expr.rs#L98) | `Union`, `Intersection`, `Difference` |
| `QueryKind` | [semantic/expr.rs:116](../../crates/behavior-core/src/semantic/expr.rs#L116) | `Select`, `Where`, `Set` |
| `Kind` | [semantic/module.rs:11](../../crates/behavior-core/src/semantic/module.rs#L11) | `Enum`, `Nominal`, `Entity`, `Derived`, `Invariant`, `Action`, `Constraint`, `Read`, `Command` |
| `ParamRole` | [semantic/module.rs:43](../../crates/behavior-core/src/semantic/module.rs#L43) | `Read`, `State`, `Input`, `Context` |
| `Item` | [semantic/module.rs:393](../../crates/behavior-core/src/semantic/module.rs#L393) | `Field`, `Derived` |
| `Over` | [semantic/module.rs:410](../../crates/behavior-core/src/semantic/module.rs#L410) | `Query`, `Param` |
| `ReadBody` | [semantic/module.rs:478](../../crates/behavior-core/src/semantic/module.rs#L478) | `Value`, `Project` |
| `SemanticProfile` | [semantic/types.rs:14](../../crates/behavior-core/src/semantic/types.rs#L14) | `Legacy`, `CommandIntents` |
| `Prim` | [semantic/types.rs:50](../../crates/behavior-core/src/semantic/types.rs#L50) | `Bool`, `Int`, `Decimal`, `String` |
| `Unit` | [semantic/types.rs:96](../../crates/behavior-core/src/semantic/types.rs#L96) | `Dimensionless`, `Nominal` |
| `Type` | [semantic/types.rs:122](../../crates/behavior-core/src/semantic/types.rs#L122) | `Bool`, `Int`, `Decimal`, `String`, `Option`, `Enum`, `Nominal`, `Exact`, `Id`, `Entity` |
| `Conv` | [semantic/types.rs:198](../../crates/behavior-core/src/semantic/types.rs#L198) | `Keep`, `ToDecimal`, `Some` |
| `CmpOp` | [semantic/types.rs:206](../../crates/behavior-core/src/semantic/types.rs#L206) | `Eq`, `Ne`, `Lt`, `Le`, `Gt`, `Ge` |
| `ArithOp` | [semantic/types.rs:216](../../crates/behavior-core/src/semantic/types.rs#L216) | `Add`, `Sub`, `Mul`, `Div` |
| `OpSig` | [semantic/types.rs:224](../../crates/behavior-core/src/semantic/types.rs#L224) | `Cmp`, `Arith`, `And`, `Or`, `Not`, `In`, `IsNone`, `IsSome`, `ValueOr`, `Some`, `ToDecimal`, `Wrap`, `Unwrap` |
| `TypeCode` | [semantic/types.rs:242](../../crates/behavior-core/src/semantic/types.rs#L242) | `TypeMismatch`, `OpNotAllowed`, `EmptyIn`, `NestedOption`, `LossyConversion` |
| `K` | [semantic/types.rs:317](../../crates/behavior-core/src/semantic/types.rs#L317) | `Num`, `Ratio`, `Unit`, `Other` |
| `Value` | [semantic/value.rs:14](../../crates/behavior-core/src/semantic/value.rs#L14) | `Bool`, `Int`, `Dec`, `Str`, `None`, `Entity`, `Exact` |
| `ModuleDecoderProfile` | [wire.rs:44](../../crates/behavior-core/src/wire.rs#L44) | `Exact`, `Lifecycle`, `Queries`, `Reads`, `Commands` |
| `WType` | [wire.rs:70](../../crates/behavior-core/src/wire.rs#L70) | `Bool`, `Int`, `Decimal`, `String`, `Option`, `Enum`, `Nominal`, `Exact`, `Id`, `Ref`, `Entity` |
| `Role` | [wire.rs:87](../../crates/behavior-core/src/wire.rs#L87) | `State`, `Input`, `Context` |
| `DerivedKind` | [wire.rs:94](../../crates/behavior-core/src/wire.rs#L94) | `Derived`, `Rule` |
| `WLifecycle` | [wire.rs:190](../../crates/behavior-core/src/wire.rs#L190) | `Create`, `Remove` |
| `WItem` | [wire.rs:242](../../crates/behavior-core/src/wire.rs#L242) | `Field`, `Derived` |
| `WReadBody` | [wire.rs:250](../../crates/behavior-core/src/wire.rs#L250) | `Value`, `Project` |
| `OpName` | [wire.rs:289](../../crates/behavior-core/src/wire.rs#L289) | `Eq`, `Ne`, `Lt`, `Le`, `Gt`, `Ge`, `Add`, `Sub`, `Mul`, `Div`, `And`, `Or`, `Not`, `IsNone`, `IsSome`, `Some`, `ToDecimal`, `Unwrap`, `ValueOr`, `Exists`, `Referenced`, `Count`, `Union`, `Intersection`, `Difference` |
| `LambdaOp` | [wire.rs:322](../../crates/behavior-core/src/wire.rs#L322) | `Where`, `Any`, `All`, `Sum`, `Min`, `Max`, `Unique` |
| `WExprKind` | [wire.rs:361](../../crates/behavior-core/src/wire.rs#L361) | `Lit`, `Field`, `Param`, `Derived`, `Op`, `In`, `Wrap`, `Rescale`, `Select`, `Lambda`, `StrictUnwrap`, `EnumMap` |
| `DecodeError` | [wire.rs:437](../../crates/behavior-core/src/wire.rs#L437) | `Structure`, `UnsupportedVersion`, `NeedsLifecycleVersion`, `NeedsQueryVersion`, `NeedsReadVersion` |
| `Decoded` | [wire.rs:876](../../crates/behavior-core/src/wire.rs#L876) | `Set`, `Lifecycle` |
| `Fault` | [conformance.rs:12](../../crates/behavior-store/src/conformance.rs#L12) | `BeforeWrite`, `AfterWrite` |
| `LandOn` | [conformance.rs:139](../../crates/behavior-store/src/conformance.rs#L139) | `FirstRead`, `Commit` |
| `ScheduleAt` | [conformance/creation.rs:10](../../crates/behavior-store/src/conformance/creation.rs#L10) | `BeforeCreate`, `AfterAbsentGenesis`, `AfterGenesis`, `BeforeHead`, `AfterHead` |
| `Scheduled` | [conformance/creation.rs:18](../../crates/behavior-store/src/conformance/creation.rs#L18) | `Publish`, `Commit` |
| `Mode` | [conformance/creation.rs:23](../../crates/behavior-store/src/conformance/creation.rs#L23) | `Normal`, `NoPublication`, `GenesisOnly`, `MissingHead`, `MissingSeed`, `CorruptContent`, `CorruptAnchor`, `MissingRefs` |
| `CreateFault` | [conformance/creation.rs:37](../../crates/behavior-store/src/conformance/creation.rs#L37) | `BeforePublish`, `AfterPublish` |
| `ReadFault` | [conformance/creation.rs:42](../../crates/behavior-store/src/conformance/creation.rs#L42) | `Genesis`, `Head`, `VersionAt`, `Version`, `Record`, `Removed`, `Incoming`, `Keys`, `Used`, `FieldIndex` |
| `StoreError` | [documents.rs:45](../../crates/behavior-store/src/documents.rs#L45) | `HistoryInvalid`, `Contract`, `StateConflict`, `NothingToCommit`, `EntityNotFound`, `EntityDeclarationMismatch`, `SchemaMismatch`, `BundleInvalid`, `EvidenceRequired`, `EvidenceMismatch`, `EntityUniverseChanged`, `GenesisInvalid`, `EntityIdAlreadyUsed`, `DanglingReference`, `Backend`, `Migration` |
| `Require` | [documents.rs:348](../../crates/behavior-store/src/documents.rs#L348) | `None`, `CommitAuthorization` |
| `EvidencePolicyDocument` | [documents.rs:411](../../crates/behavior-store/src/documents.rs#L411) | `Legacy`, `Trusted` |
| `CommitEvidence` | [documents.rs:644](../../crates/behavior-store/src/documents.rs#L644) | `Legacy`, `Trusted` |
| `Entry` | [journal.rs:21](../../crates/behavior-store/src/journal.rs#L21) | `Creation`, `Transition` |
| `CasOutcome` | [lib.rs:33](../../crates/behavior-store/src/lib.rs#L33) | `Applied`, `HeadMoved` |
| `ExecutionMode` | [store.rs:43](../../crates/behavior-store/src/store.rs#L43) | `Fresh`, `ArchivedRead`, `Replay` |
| `DecisionPurpose` | [store.rs:703](../../crates/behavior-store/src/store.rs#L703) | `Current`, `Historical` |
| `EvidencePurpose` | [store.rs:3798](../../crates/behavior-store/src/store.rs#L3798) | `Current`, `Archived` |
| `SessionStatus` | [store/session.rs:27](../../crates/behavior-store/src/store/session.rs#L27) | `Ready`, `Prepared`, `Quarantined`, `CommittedUndelivered`, `ObservationUndelivered` |
| `Outcome` | [checks.rs:21](../../crates/behavior-verify/src/checks.rs#L21) | `Proven`, `Counterexample`, `Inconclusive` |
| `Search` | [checks.rs:191](../../crates/behavior-verify/src/checks.rs#L191) | `Unsat`, `Unknown`, `Models` |
| `Expect` | [confirm.rs:18](../../crates/behavior-verify/src/confirm.rs#L18) | `ReferenceFails`, `RuleFails`, `Error`, `SemanticError`, `Reason` |
| `EncodeError` | [encode.rs:39](../../crates/behavior-verify/src/encode.rs#L39) | `Unsupported` |
| `Term` | [encode.rs:47](../../crates/behavior-verify/src/encode.rs#L47) | `Plain`, `Opt` |
| `ErrKind` | [encode.rs:63](../../crates/behavior-verify/src/encode.rs#L63) | `DivisionByZero`, `Overflow`, `Narrowing` |
| `Binding` | [encode.rs:110](../../crates/behavior-verify/src/encode.rs#L110) | `Entity`, `Scalar` |
| `FactKind` | [encode.rs:174](../../crates/behavior-verify/src/encode.rs#L174) | `Exists`, `Used`, `Refd` |
| `Nice` | [encode.rs:1176](../../crates/behavior-verify/src/encode.rs#L1176) | `Raw`, `Scale`, `Full` |
| `StepKind` | [encode.rs:1187](../../crates/behavior-verify/src/encode.rs#L1187) | `Constraint`, `InvariantPre`, `Precondition`, `Effect`, `CommandGuard`, `CommandPayload`, `Postcondition`, `InvariantPost`, `ConstraintPost`, `InvariantGlobal`, `Lifecycle`, `Integrity` |
| `Narrow` | [encode/relational.rs:45](../../crates/behavior-verify/src/encode/relational.rs#L45) | `None`, `Pred`, `NotPred`, `Eq` |
| `GovernanceError` | [governance.rs:24](../../crates/behavior-verify/src/governance.rs#L24) | `Invalid`, `Canonicalization` |
| `EvidenceRole` | [governance/trusted.rs:561](../../crates/behavior-verify/src/governance/trusted.rs#L561) | `Verifier`, `Waiver` |
| `GovernanceSubject` | [governance/trusted.rs:699](../../crates/behavior-verify/src/governance/trusted.rs#L699) | `Module`, `Migration` |
| `Shape` | [governance/trusted/bundle_evidence.rs:98](../../crates/behavior-verify/src/governance/trusted/bundle_evidence.rs#L98) | `String`, `Boolean`, `Array`, `Value` |
| `CheckKind` | [lib.rs:32](../../crates/behavior-verify/src/lib.rs#L32) | `DeadAction`, `EvaluationError`, `Postcondition`, `Preservation`, `Redundancy`, `Vacuity` |
| `ProfileError` | [lib.rs:100](../../crates/behavior-verify/src/lib.rs#L100) | `Invalid` |
| `Expect` | [migration.rs:51](../../crates/behavior-verify/src/migration.rs#L51) | `TransformError`, `Breaks` |
| `Answer` | [migration.rs:185](../../crates/behavior-verify/src/migration.rs#L185) | `Unsat`, `Unknown`, `Models` |
| `Sexp` | [smt.rs:6](../../crates/behavior-verify/src/smt.rs#L6) | `Atom`, `Str`, `List` |
| `SmtError` | [smt.rs:13](../../crates/behavior-verify/src/smt.rs#L13) | `Parse`, `Value` |
| `SmtValue` | [smt.rs:139](../../crates/behavior-verify/src/smt.rs#L139) | `Bool`, `Int`, `Rational`, `Str` |
| `UnknownReason` | [solver.rs:24](../../crates/behavior-verify/src/solver.rs#L24) | `SolverUnknown`, `ResourceLimit`, `WallClockGuard`, `Error` |
| `SolverAnswer` | [solver.rs:43](../../crates/behavior-verify/src/solver.rs#L43) | `Sat`, `Unsat`, `Unknown` |
| `SolverError` | [solver.rs:59](../../crates/behavior-verify/src/solver.rs#L59) | `Spawn` |

Checkpoint037 updates exact Store/test source identities and links the constructed-history-hash contract. Counts are unchanged; native correspondence and per-construct executed comparison coverage remain open.
