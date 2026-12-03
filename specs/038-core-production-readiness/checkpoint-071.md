# 071 — Actual analyzed Rust integer dispatch

The unmodified analyzed Rust `eval::is_integer` body now agrees with the independent `Expressions.integerType` function across the complete existing data-level Type relation. The relation preserves nominal/enum names, ordered members, operation masks, scales and digest bytes. The classification law has no desired-result premise and does not restrict its domain to a few integer examples.

This establishes a source-linked component of P2, not whole native execution correctness. The explicit logical `Arc` dereference returns the immutable represented value. Native allocation/lifetime/heap adequacy, analysis/native compiler and cfg correspondence, full normalization/evaluation/P1–P8, complete observations/Safety, performance and release remain open. No production Rust code changes in this checkpoint.

## Checked subjects and controls

| Check | Performed result |
|---|---|
| Original production source extraction | Complete structured `is_integer` body; no substituted body or added opacity/exclusion |
| Original fresh proof |13 application modules,9 independently frozen obligations, expected-type/axiom audit and fresh selected-root default kernel pass |
| Actual benign Rust source | Complete1,631-file private subject with only an appended comment; same full proof checks pass |
| Generated source reproduction | Five generated Lean files reproduced byte-for-byte from each accepted subject's retained IR |
| Actual wrong Rust dispatch | Only `Int => true` becomes `Int => false`; generated body compiles, exact dispatch claim rejects |
| Weakened theorem | All application modules compile; expected-type audit rejects |
| Injected axiom | All application modules compile; transitive-axiom audit rejects |
| Corrupted proof terms | Fresh default kernel rejects the actual changed term on both positive subjects |
| Independent retained-result revalidation | `evaluation-dispatch071-result001` closes0 |
| Native source fence | All1,631 quality019 source inputs remain exact |

The9 roots cover primitive comparison, complete native classification, the complete related-type law, nominal metadata transfer, totality and integer/Boolean/optional/exact distinctions. The selected closure has3,533 declarations and only `Classical.choice`, `Quot.sound` and `propext` as axioms. Both complete original exports are12,391,785bytes with SHA-256 `b23fce342f8ea029d1f2baef2dc20ac5e85572bf482a154e585b40e13344017e`. Fresh checking covers selected-root dependencies, not every imported constant.

The analyzed compiler is1.100.0-nightly; production validation uses Rust1.98.1. This checkpoint does not turn the source-linked data-view result into a binary/heap/compiler certificate or a full P2 theorem. The actual Rust mutation is tested through extraction and proof rejection; no new native binary performance result is claimed.

[Frozen obligations](inputs/evaluation-dispatch-roots071.json), [source-bound result](evidence/evaluation-dispatch-071.json), and [correspondence contract](contracts/correspondence.md) record the exact boundary.

## Complete evidence and operational qualification

The package retains both complete1,631-file private Rust subjects, original production/benign/mutant extractions, generated sources, model/bridge sources, commands and full outputs, complete original/invalid raw proof terms and all recorded setup/development failures. Unchanged dependencies are identified by the exact parent commit. Compiler caches and redundant gzip transports remain private with restoration ledgers; no raw proof terms are truncated or omitted.

The first setup attempted a reclaimed historical import cache. The second showed that main `.olean` files alone omit required companion data. A later attempted metadata filter also failed. The complete pinned compiler-library context is3,600 files/201,918,398bytes; its272 main modules account for45,675,496bytes. Fresh jobs share the exact complete owned context by links and validate its frozen manifest. It grants no inherited application correctness.

Setup red003 stopped at an attribute syntax error. Red004 reached the intended three missing-law failures before implementation. Development001 exposed discriminant reduction and development003 only an unused simp argument. All original failures retain their failed outcomes. For red001/red002, the recorded controller versions are explicitly post-termination reconstructions from exact recorded edits, not independently captured at-run source hashes. Convergence taskT052 tracks the forward capture/restoration gap.

Phase45 preserves original clocks, boot, repair allowance and all physical caps. It has a real unknown-selector red, exact three-edit inverse frame and six green controls. Both positive proofs meet the prospectively declared64MiB cache/80MiB temporary margins under actual exclusive-role observations. CPU1, cache8GiB, temporary1GiB, evidence176MiB, address8GiB, Lean4GiB and child2400s remain unchanged.24 qualified closed test executables retain all original bytes while reclaiming145,531,551bytes net. Closed compiler outputs and exports retain complete preservation ledgers. The duplicate5,991,832byte worktree070 archive is referenced by its exact reachable Git object and complete fsynced private mirror.

Protected parameter artifacts, the protected MIR file, excluded process, QA/probe library, cleanup126 archive and opaque user-index backups remain untouched.

## Full-scope convergence

The current-state assessment covers14 functional requirements,6 success criteria,9 acceptance scenarios, the37 original tasks,7 execution steps and7 constitutional principles. It appends15 traceable tasks in `tasks.md`, preserving every original task entry. They decompose the existing requirements rather than defining a new completion target. The original task position remains15 complete/22 open; the additional15 work items remain open.

The audit identifies concrete current gaps: two source hashes in the coverage inventory are stale after prepared replay changes; required `inputs/performance.json` is absent; the readiness matrix mixes historical source references; full P1–P8 and final-source reproduction remain open; the last Native endpoint diagnostic still misses50/100ms. Native Session/journal/delivery functionality and tests already implemented are retained.

Continue the existing implementation with complete model/admission/execution ownership and the remaining source relations, followed by full coverage, endpoint/lifecycle and release qualification. No task, assurance policy, LegacySync identity/completion default, deployment or main-branch merge is promoted by this helper result.
