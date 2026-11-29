# Authorized architecture trial 001

The user authorized the [architecture checkpoint](../architecture-complexity-checkpoint-20261128.md)
on 28 November 2026. Goal creation: 18:59:05 UTC. Total cap: 16 active engineering
hours, including at most four hours of new tooling. Budget charges are cumulative;
no reset on correction. The external create-once start record is
`future_evidence:architecture-checkpoint-001/start.json`. The main036 spec and
153-task completion contract remain unchanged.

## First implementation hypothesis

Consolidate ownership into a session and a typed state/index kernel, keeping
the original invoke/commit/observation functions shared. Remove the independently
maintained full version map from the index if its confirmation checks can use
an exact subject-bound point version captured before invocation. Preserve full
payload and metadata in the original Store. A new read/selection failure must
select the original path, not manufacture a new semantic refusal.

This is a hypothesis, not an authorized weakening of correspondence. The point
version must belong to the same exact head and entity as the staged index row;
commit confirmation still checks actual parent, child head, actual changes and
revision/creation metadata. Equal content alone grants no authority. An absent
or incompatible index can be rebuilt without granting imported authority.

### Source review decision before candidate implementation

The point-read hypothesis was rejected: the actual `Views::apply` body uses the
retained old EntityVersion only for its Child revision. Keep that scalar inside
the typed child row instead. This removes the full duplicate version map without
introducing a backend lookup, a new error/fallback path or a new Store/point-read
correspondence obligation. Parent metadata and complete payloads remain in Store.
The typed child revision is seeded from the canonical version and advances only
after the existing exact actual-receipt checks. No correctness gate is weakened.

## Gates and execution order

- [ ] C1 Freeze actual three-module interface, ownership/invariants, complete
  B01–B10 mapping, native dependency inventory and expected end-to-end theorem.
- [x] C2 Observe actual regression/control reds, implement the runtime seam
  through real shared executable code, retain actual native source/build identity.
- [ ] C3 Establish general actual-code correspondence for the admitted fragment
  and fallback with expected-type, axiom and fresh-kernel checks. Existing twenty
  helper roots may be reused; they cannot satisfy this gate alone.
- [x] C4 Execute complete bytes/lifecycle/fault controls against original Core.
- [x] C5 Run predeclared D1/D2/D3/D5 diagnostic pilots: three full-operation
  observations plus separate diagnostics, fresh establishment and direct two-step
  totals; no primary measurement promotion or p95 claim.
- [x] C6 Publish source-bound pass or failed-checkpoint result with cumulative
  engineering/tooling charges, residual costs and exact unmet gates.

Reuse the current runner, resource profiles, source freezing, oracle and kernel
checking. Heavy runs remain serial. Qualify, losslessly retain and reclaim only
closed owned caches when capacity requires it; do not touch shared SDK/GC roots
or unrelated033 artifacts. All repairs, builds, proofs and cleanup count toward
the cap. A need for a new general toolchain, exhausted tooling allowance or total
cap produces a failed checkpoint and a new decision, not automatic continuation.

## Constitution and claim limits

Exact original observations, identities, first errors, command order and performed
effect/error behavior remain authoritative. Unknown dependency selects original
fallback. Source/ABI/cfg/context and legitimate generic primitive obligations
remain explicit. No opaque desired-projection/result premise is permitted.
Tests precede changed runtime logic. No production adoption, new crypto backend,
compact migration, whole-language expansion, replay-free receiver or Q6 claim.

This file tracks the bounded trial only. Its markers do not alter `tasks.md` or
declare full036 completion. No new general experiment framework is planned.

Runtime evidence: actual612 completed77 scoped controls and12 physical complete
original-byte comparisons with source/ABI/cfg/closure/storage checks. Actual613
rebuilt the typed kernel with its installed phase changed to Active: exactly the
original-observation comparison failed (3 view tests passed,1 failed). The exact
passing612 kernel bytes were restored afterward. C1/C3 remain open; these runtime
results do not establish the general native theorem.

## Closing decision

The bounded trial closes with **Rework**, documented in [result.md](result.md).
All32 predeclared pilot observations completed with64 complete-original-byte
comparisons and qualified final closure. Actual614/615 stopped at the unchanged
host-memory floor;615 retained successful Charon IR/inventory and actual
translation diagnostics on required Views/session paths. C1/C3 remain explicitly
unmet. The existing extraction default was restored, and the passing612 Rust and
fixture source bytes were checked again. Budget, evidence index, complete pilot
data and requested next architecture/method decision accompany the result.

This closes the authorized checkpoint, not the original036 feature or its153
tasks. No primary acceptance slots, production adoption or new contract is claimed.
