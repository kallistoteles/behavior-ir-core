# Stage 177 — Journal staging ownership

Stage 160's Journal attempted to delete a staging pathname even when an exclusive open failed. A fresh worker reproduced the resulting deletion by placing earlier bytes at its next staging name. The corrected writer enters the cleanup path only after it has successfully created its own staging file. The failed creation leaves the genesis absent and the earlier bytes intact. An exact retry then establishes the store, and reopening the same initialization returns the same history. [Draft PR 43](https://github.com/kallistoteles/behavior-ir-core/pull/43) · [Native failure and recovery audit](evidence/staging177/audit.json)

## Boundary exercised

| Subject | Collision result |
| --- | --- |
| Stage 160 production body with the new regression | The child reported the creation error and the earlier staging file was gone |
| Corrected Journal, tmpfs | The bytes survived and exact creation and retry passed |
| Corrected Journal, local ext4 | The same regression and all nine Journal tests passed |

The corrected build passed 98 active Store unit tests and five existing diagnostics were ignored. The nine Journal tests include the 72 configured process exits across creation, transitions, action support and migration support, plus four injected operational errors. The ext4 diagnostic used a private directory on the local data volume. Peak sampled test storage was 45,056 bytes and the directory was empty after the test process closed. [Native receipts](evidence/staging177/native.json) · [Full Store unit suite](evidence/staging177/store-unit.json) · [Ext4 profile and result](evidence/staging177/ext4-result.json)

The first ext4 launcher stopped before invoking the tests because it tried to wrap a directory file descriptor in a Python file object. The retry synced the raw directory descriptors. The first Store-suite controller also rejected its own count of single-line result messages. The complete raw output and the successful corrected receipt are retained. The consumer job passed on draft PR 43 and the full hosted repository job was running at the evidence cutoff. [Reproduction archive](evidence/staging177/archive-index.json) · [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48480197009)

## Source and mathematical obligations

A narrow source lowering recognizes both writers' actual staging-open and cleanup scopes, both write slices, atomic rename, the file and directory barriers, and the complete read guard path. It also checks the action and migration Session suffixes that retain original support before entering commit. The proof checks twelve roots against the emitted sequences. It covers the actual red cleanup behavior, preservation of an occupied staging name by the corrected order, exact complete publication, a visible file after rename, and the ambiguity of an error after the directory barrier. It also checks the read barriers and the support failure path. The earlier cleanup assumption and a Rust ordering control that moves file sync after rename both fail the independent Lean claims. [Lowered source receipt](evidence/staging177/lowering.json) · [Kernel results](evidence/staging177/proof.json)

The interpretation assumes a stable writer lock and private directory, successful exclusive creation, exact writes, atomic same-directory rename and honest file and directory sync. The cleanup-success law uses a successful unlink on the owned name. The source lowering covers the recognized control paths, and its effects use these explicit filesystem premises. Compiler, complete index and transactional-state refinement, power-loss behavior and the full physical release gate remain open. [Journal contract](contracts/journal.md) · [Production-readiness ledger](readiness.md)
