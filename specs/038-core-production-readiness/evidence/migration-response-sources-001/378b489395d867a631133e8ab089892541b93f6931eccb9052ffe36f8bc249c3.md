# Core038 source and schema inventory

This catalogs the current syntax and schema surface. It does not certify execution or establish per-construct test coverage. All native correspondence roots P1–P8 remain open. Test links below are candidate regression evidence, not a passing coverage matrix.

Canonical machine-readable fields, types, locations, attributes, schema pointers and hashes are in [coverage.json](coverage.json.gz). Planned whole-Core theorem requirements are in [contracts/correspondence.md](contracts/correspondence.md).

| Captured surface | Count |
|---|---:|
| rust_source_files | 70 |
| schemas | 19 |
| declarations | 597 |
| enums | 100 |
| variants | 433 |
| fields | 1712 |
| callables | 1795 |
| uppercase_literal_sites | 740 |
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
| invocation | P1, P2, P6, P7 — open | [invocation_conformance.rs](../../crates/behavior-core/tests/invocation_conformance.rs), [invocation_documents.rs](../../crates/behavior-core/tests/invocation_documents.rs), [invocation_replay.rs](../../crates/behavior-core/tests/invocation_replay.rs), [invocation_recovery.rs](../../crates/behavior-core/tests/invocation_recovery.rs) |
| reads | P1, P2, P6, P7 — open | [read_eval.rs](../../crates/behavior-core/tests/read_eval.rs), [read_replay_integrity.rs](../../crates/behavior-core/tests/read_replay_integrity.rs), [read_admission.rs](../../crates/behavior-core/tests/read_admission.rs) |
| migrations | P1, P2, P6, P7 — open | [migration_admission.rs](../../crates/behavior-core/tests/migration_admission.rs), [migration_apply.rs](../../crates/behavior-core/tests/migration_apply.rs) |
| commands | P1, P2, P6, P7 — open | [command_evaluation.rs](../../crates/behavior-core/tests/command_evaluation.rs), [command_identity.rs](../../crates/behavior-core/tests/command_identity.rs), [command_replay.rs](../../crates/behavior-core/tests/command_replay.rs), [session_protocol.rs](../../crates/behavior-store/tests/session_protocol.rs) |
| identities-and-observations | P1, P6, P7 — open | [record_validation.rs](../../crates/behavior-core/tests/record_validation.rs), [canonical.rs](../../crates/behavior-core/tests/canonical.rs), [hash_properties.rs](../../crates/behavior-core/tests/hash_properties.rs), [serialize.rs](../../crates/behavior-core/tests/serialize.rs), [source_location_portability.rs](../../crates/behavior-core/tests/source_location_portability.rs), [history_identity_reuse.rs](../../crates/behavior-store/tests/history_identity_reuse.rs) |
| reuse | P3 — open | [resulting_state_metamorphic.rs](../../crates/behavior-core/tests/resulting_state_metamorphic.rs), [resulting_state_commit_faults.rs](../../crates/behavior-store/tests/resulting_state_commit_faults.rs), [history_identity_reuse.rs](../../crates/behavior-store/tests/history_identity_reuse.rs) |
| session-and-publication | P4, P5, P6, P8 — open | [session_protocol.rs](../../crates/behavior-store/tests/session_protocol.rs), [journal_backend.rs](../../crates/behavior-store/tests/journal_backend.rs), [creation_contract.rs](../../crates/behavior-store/tests/creation_contract.rs), [creation_recovery.rs](../../crates/behavior-store/tests/creation_recovery.rs), [session.rs](../../consumer/tests/session.rs) |
| history-replay | P7 — open | [history_integrity.rs](../../crates/behavior-store/tests/history_integrity.rs), [replay_evidence_authority.rs](../../crates/behavior-core/tests/replay_evidence_authority.rs), [history_identity_reuse.rs](../../crates/behavior-store/tests/history_identity_reuse.rs) |
| governance-and-program-evidence | P1, P2, P4, P7 — open | [trusted_governance.rs](../../crates/behavior-store/tests/trusted_governance.rs), [strict_bundle_evidence.rs](../../crates/behavior-store/tests/strict_bundle_evidence.rs) |
| public-and-support-interfaces | P1, P8 — open | [builder.rs](../../crates/behavior-core/tests/builder.rs), [pretty_roundtrip.rs](../../crates/behavior-core/tests/pretty_roundtrip.rs), [conformance.rs](../../crates/behavior-store/tests/conformance.rs) |

## Enum constructors

Every variant includes its tuple/named fields in the machine catalog. The39 previously inventoried enum variant lists were independently retained and checked. This expanded syntax catalog also contains policy, protocol, replay and implementation types; that does not make them additional language forms.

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
| `SessionStatus` | [store/session.rs:24](../../crates/behavior-store/src/store/session.rs#L24) | `Ready`, `Prepared`, `Quarantined`, `CommittedUndelivered`, `ObservationUndelivered` |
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

## Contract precedence

- Current source-bound Core semantics and explicit038 requirements govern this inventory.
- 004 numeric exact closure supersedes the rounded operations table in003;003 remains relevant for the six explicit rounding modes.
- 013 canonical command multisets supersede historical ordered-command wording in036.
- Historical schema files and constants do not imply fresh module acceptance.
- MAX_BITS=511 in actual exact.rs is the runtime bound; loose512-bit prose is not an alternate native domain.

## Limits

This is the explicit source syntax union, with cfg attributes retained and inline test-only items omitted. It is not the compiled monomorphized extraction/call closure. Uppercase literal sites contain diagnostics, labels and tags, so they are not an assertion that every literal is an emitted error. Historical schemas/constants are cataloged without broadening fresh module acceptance beyond0.4–0.8. Numeric limits are read from actual MAX_DIGITS/MAX_BITS constants.

The complete comparison, generic independent formal semantics, source/library refinements and final native theorem evidence remain open.037 evidence remains valid only for its original normalized fragment.

The full catalog uses standard gzip JSON. `inputs/coverage_inventory.py check` reads it with a32MiB decoded bound and compares the complete current source inventory. The previous exact catalog and refreshed generator/linked-reference provenance are preserved in [the codec mapping](evidence/cleanup-coverage052-manifest.json).

Invocation reuse refresh: the current syntax catalog includes the fresh prepared invocation adapter and complete fresh-record hash reuse. The invocation family links their candidate contract and native LD8 work fixture. This inventory does not discharge any native/P1–P8 correspondence obligation.

Prepared migration refresh: the migrations and session/publication families bind the actual exact-parent regression and its contract. The 32 schedules and full uncontended publication products are finite native checks, not P1–P8 proofs.

Migration retry refresh: the two internal product/parent helpers and exact-original retry contract are inventoried. Native lost-ack/time/wrong-result/authenticated controls remain finite evidence; all whole-Core correspondence roots stay open.
