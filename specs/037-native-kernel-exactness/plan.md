# Implementation Plan: Native Kernel Exactness Gate

**Branch**: `research/037-native-kernel-exactness-20261129` | **Date**: 2026-11-29 | **Spec**: [spec.md](spec.md)

## Summary

Execute ADR0001 G0/G1 only: a genuinely executed small stable-Rust kernel, extracted unchanged and proved against an independently specified normalized LD8 finish relation. Own typed finite lists avoid JSON, BTreeMap/String models and host effects in the semantic closure. Separate binding refusal, unconditional semantic assignment and ordered provisional version/history checks. Maintain exact per-parent active counts by actual point maintenance and prove equality to independent reconstruction. No Session/commit/delivery or whole036 theorem is claimed.

## Technical Context

**Language/Version**: Native pinned Rust1.98.1; existing analysis Rust nightly2026-09-17, Charon/Aeneas pins; Lean4.36.0-rc2 with the existing prepared Aeneas backend. No version changes or new packages.

**Primary Dependencies**: Standard owned Box representation and scalar checked arithmetic; pinned extraction/model/tool semantics explicitly inventoried. Reuse existing proof type/axiom/fresh-kernel checker. Existing candidate collection/string interpretations are not admitted.

**Storage**: New private supervisor work `/var/tmp/behavior-ir-core036-v2/w037`, artifacts `specs/037-native-kernel-exactness/evidence`; older w001 tool materialization is read-only reused input, not a new cold install. Source/proof/command snapshots are retained. No application persistence.

**Testing**: Real native integration tests before implementation; general extracted-source proofs; accepting proof path plus wrong source/result/type/axiom/dependency controls and an equivalent-source accepting control.

**Target Platform**: Current Linux x86-64 host; one supervised process tree/CPU worker, no network installs.

**Project Type**: Isolated research library and source-proof gate, outside production workspace dependencies.

**Performance Goals**: No latency claim. Reference scans, allocation and copying remain explicit; this is not the indexed G4 implementation.

**Constraints**: Eight cumulative engineering hours from actual goal creation, including at most two tooling hours. All initial setup time is conservatively charged to both; repairs/cleanup do not reset clocks. Per-attempt actual resource limits are frozen before execution. Stop if another general translation/toolchain support series is needed.

**Scale/Scope**: Arbitrary finite representable rows and Core identifiers/counters in the normalized profile; no N/H proof cap. Full native document/admission normalization, legacy-native equality, physical commit/delivery, crypto, Q6 and production are excluded and remain separate unestablished claims.

## Constitution Check

Pass before research and again after design: deterministic typed code only; no AI in runtime; genuine red tests; source/spec/input/tool binding; no custom target-result assumptions; no new unsafe code; captured context and exact namespace/error semantics; explicit old/new claim distinction; no new compiler/dependency/crypto framework. Ordinary Rust/Box/scalar/extractor/resource assumptions are named and justified. None replaces domain-specific equality. Spec Kit feature037 does not edit036 spec/plan/tasks or promote its evidence. The active feature selection changes prospectively, with its original bytes retained.

## Project Structure

```text
specs/037-native-kernel-exactness/
  spec.md plan.md research.md data-model.md quickstart.md tasks.md
  contracts/profile.md contracts/proof.md inputs/ evidence/
experiments/kernel037/
  Cargo.toml Cargo.lock src/lib.rs tests/contract.rs
  proofs/Model.lean proofs/Representation.lean proofs/ProofRoot.lean
  run_gate.py runner.py tests/test_runner.py
```

The Rust crate is standalone (`[workspace]`) with no third-party dependencies. Its actual library is called by native integration tests and extracted from the exact same frozen source. The independent Model is written before source proof. Source/generated files, stable/analysis cfg, expected root types and checking context are frozen per attempt. Historical records remain create-once.

## Research Decisions

See [research.md](research.md). Existing tools are materialized but full route readiness is not assumed. Primary source hypothesis: owned algebraic lists/Box and explicit scalar operations; no early-return loops, higher-order/returned-borrow methods or Debug formatting in the extracted closure. Scalar/Box models are documented generic tool semantics. Actual extraction and complete dependency/axiom review are mandatory.

## Execution and stop policy

1. Freeze G0 source/semantic profile, outcome stages, primitive inventory, allocation and statement schemas.
2. Write independent Model and native contract tests. Observe a compiled meaningful red against a stub before passing implementation.
3. Implement actual kernel and exercise all declared outcome branches; no only-fixture proof.
4. Extract and inventory actual source. Instantiate/freeze independently expected exact theorem types before proof checking.
5. Prove initialization, byte equality/lookup/frame, finish exactness and exact maintained counts; require total returned results under declared source/resource assumptions, not partial WP.
6. Run expected-type/transitive-axiom/fresh-kernel checks, source/result and malformed-proof controls; source changes invalidate their dependent results.
7. Publish exact gate outcome and FR/SC/task disposition; report stopping/support/resource failures separately. A failed investigation can close with Rework while kernel-proof completion remains false and its proof tasks unmet.

Heavy commands stay serial and bounded. Reuse the existing process/storage observer implementation via a small037 profile-admission adapter; do not alter old036 validators or records. New resource roots/quotas account for attributable037 growth; read-only reused w001 tools and actual whole-filesystem free floors are declared. No test-injected resource observer. Do not copy full SDKs per run. Cleanup is permitted only if actually needed, with qualified closed ownership and losslessly retained evidence.

## Complexity Tracking

No Constitution exception. Owned recursive scans are a correctness reference with explicit resource/stack qualification, not a production optimization or a replacement generic library. If this representation requires a new support series, stop at the predeclared method gate instead of growing infrastructure.

## Closing deviations and gate result

Rework: actual source extraction/translation succeeded; the reused pinned Lean SDK failed imports in both Lake and direct execution. No general source root was accepted and no support series was started. The canonical workspace gate passed format then stopped on offline num-bigint availability; isolated native tests/fmt/Clippy passed.

The initial kernel/adapter had genuine reds. Later read-only frame projections and supplementary coverage lacked a separate observed red; this does not meet full Constitution test-first compliance and is not waived for merge. Plain typed enums avoid adding thiserror to the no-dependency extraction experiment. Narrow Clippy allowances preserve explicit first-order matches and avoid additional heap indirection in fixed-size research outcomes. No production exception or full gate pass is claimed.

## User-authorized continuation: recovery-001

A new explicit user request authorizes repairing the pinned environment and completing the remaining source proofs. The closed first allocation and its Rework evidence remain unchanged. New work w038 has a prospective one-hour environment/first-proof repair cap and eight-hour engineering cap from goal creation1795967263; neither resets on repair. Exact local SDK archive reuse, isolated complete SDK installation and existing prepared backend are permitted; no new versions/compiler framework. Actual source equality plus independent type/axiom/fresh-kernel/mutant evidence must pass before general finish/view work expands. New limits/roots are in inputs/recovery-001/. New results go under evidence/recovery-001/; prior reports/assessments stay historical.

## Recovery001 actual result

The full original publisher SDK was restored once underw038 with exact archive hash and unchanged ELF executable sections. Restoring files alone did not fix import:4GiB address-space mapped exactly at the limit with only~461MB RSS. The prospectively recorded8GiB change made the same source import pass. The first source proof and controls qualified within the one-hour gate. Existing nonincremental actual-root inventories avoided an observed inotify quiescence failure without injecting observers or changing old supervisor code.

Seven full profile roots now pass the actual-source expected-type/axiom/fresh selected-root kernel checker. Nine real stable-Rust tested and reextracted source variants reject; a benign variant accepts. Full native/legacy integration is not implied. The broader quality attempt passed workspace format/Clippy but hit the declared cache limit during test compilation. Exactly2,992,702,898 apparent bytes of owned closed reproducible Cargo outputs were reclaimed after source/log/receipt and per-file hash retention. No old work, SDK or proof export was deleted. See recovery-001-report.md for full disposition.
