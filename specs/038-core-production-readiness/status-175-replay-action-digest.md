# Stage 175 — Exact action digest reuse during history replay

The candidate reduced cold recovery by 12–15% in the measured 256-object pairs. It returned the original reply and exact head in every fresh process. The formatted candidate and a regression for the submitted digest are on draft PR 42. Stage 160 remains the selected release pending qualification. [Draft PR 42](https://github.com/kallistoteles/behavior-ir-core/pull/42) · [Independent audit](evidence/replayhash175/audit.json)

## Cold recovery

Each pair starts fresh processes over independent copies of the exact archived journal and original operation support. The interval includes Journal open, Session establishment, recovery, reply write and sync, and final head and response checks. The table shows one observation per arm per pair on private tmpfs. The repeat used the same two binaries with the opposite order. [Frozen profile](evidence/replayhash175/profile.json) · [Raw receipts](evidence/replayhash175/archive-index.json)

| Objects | Events | Order | Stage 160 | Candidate |
| --- | ---: | --- | ---: | ---: |
| 2 | 144 | Baseline first | 0.652 s | 0.668 s |
| 256 | 144 | Baseline first | 13.95 s | 12.04 s |
| 256 | 264 | Candidate first | 27.59 s | 23.43 s |
| 256 | 264 | Baseline first | 25.29 s | 22.27 s |

Every run preserved its 283 or 403 initial archive files. The audit independently recomputed the genesis, bundle and event identities from the retained bodies and verified all eight fresh-process results. The gain applies to cold recovery on these fixtures. The per-event prefix verification and the associated cost remain. [Audit](evidence/replayhash175/audit.json) · [Exact Stage 160 build and frozen products](status-165-exact-source-resident-matrix.md)

## Source and verification

The v2 action kind check already computes the complete bundle digest and checks the candidate transition identity. The draft returns a private Rust value that borrows that exact event and carries the successful digest. The archived-policy check compares this derived digest with the event's submitted hash. The full event hash still uses the canonical encoder. Each replay pass acquires and checks its own backend result, with the original legacy and migration branches. [Measured patch](evidence/replayhash175/candidate.patch) · [Formatted draft source record](evidence/replayhash175/source-draft.json)

Thirteen v2 data and behavior replay reports and two legacy reports matched exactly. The controls include wrong bundle and policy hashes, invalid candidate identity and timestamp, changed behavior or writes, and missing or failed later backend reads. The compiled arm that carries the submitted digest reports the wrong first divergence, at event three instead of event two. The in-repository test also checks the submitted-digest case against the formatted draft. [Native controls and failure stream](evidence/replayhash175/archive-index.json)

The fresh Lean checks verify four scoped laws for deterministic repeated digest work, comparison with a provided claim, the successful candidate check, and a concrete distinction between independent reads. The laws rely on exact immutable input and deterministic native hashing. The controls bind the affected Rust paths to the tested scenarios. Full actual-source P7 and P8 composition remains open. [Lean model](evidence/replayhash175/ReplayHash.lean) · [Proof receipt](evidence/replayhash175/proof.json) · [Correspondence requirements](contracts/correspondence.md)

The exact formatted draft passed all 98 active Store unit tests, with five pre-existing ignored diagnostics. These include the new digest regression and eight existing Journal tests covering actual process exits and operational failures on tmpfs. The first full run lacked Python and its tracked harness inputs. The same test binary passed after the pinned interpreter and those files were mounted. An initial control supervisor read its candidate receipt before linking finished. It was retried after the candidate receipt completed. The archive preserves that attempt and initial Lean development failures. [Exact-source native tests](evidence/replayhash175/local-quality.json) · [Full Store unit retry](evidence/replayhash175/local-store-suite.json) · [Reproduction archive](evidence/replayhash175/archive-index.json)

The hosted consumer job passed on the formatted draft. The full hosted repository job was running at this report's evidence cutoff. [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48474930657) · [Workflow receipt](evidence/replayhash175/hosted.json)

The physical ext4 run still requires the declared disk reserves and an active allocation. The release, complete lifecycle measurements and source proof obligations remain open. [Physical admission](evidence/resident165/admission.json) · [Readiness ledger](readiness.md)
