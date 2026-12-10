# Stage 181 — Atomic creation and exact retry

The exact PR 44 candidate passed 62 native initialization and recovery tests on tmpfs. The direct Backend tests verified that retry preserves the accepted event and the original seed versions in both history formats. A compiled control that replaces the existing Memory store with the original seed failed the same test by rewinding the head. [Native results](evidence/creation181/native.json.gz) · [Independent audit](evidence/creation181/audit.json)

## What the scoped proof checks

| Case | Checked result |
| --- | --- |
| A legal initialization arrives at an absent target | Memory installs the privately checked candidate. Journal publishes one complete creation under the writer lock |
| An equivalent request arrives after later events | The existing product, head, history, indexes and retained support stay intact. Journal makes no second publication |
| Two initializers race on the same target | After the first complete publication, a refreshed equivalent request recovers it. A different original receives a conflict |
| A publication loses its acknowledgment | The caller sees the original operational error. A later exact retry can recover the same creation. Only a positively established complete foreign original changes the failed attempt to a conflict |
| Recovery finds later history with the same state content | Recovery returns that history and leaves the initial validation cache cold |

The source lowering recognizes Memory's complete candidate construction and retry branches, the Journal's locked refresh and publication guard, the public creation and error classification path, the exact original-product checks and the condition for attaching initial validity. Lean checked 17 roots with independent expected types. It rejected both replacing the accepted image on an equivalent retry and turning an operational error into success when equivalent data is found after the failure. [Native source](evidence/creation181/source.json) · [Source lowering](evidence/creation181/lowering.json) · [Kernel results](evidence/creation181/proof.json)

The laws use explicit premises for legal typed initialization, exact native structural capture, stable file locking, immutable publications, and the visibility and synchronization behavior checked in Stage 177. The model separately represents an unavailable view and a confirmed absent one. Complete representation correspondence for structural capture and whole-source Session and support composition remain open. [Publication contract](contracts/journal.md) · [Storage ordering](status-177-journal-staging-ownership.md)

## Performed checks

| Native suite | Passed |
| --- | ---: |
| Creation contract | 21 |
| Creation recovery | 16 |
| Journal integration | 23 |
| Direct Backend retry | 2 |

The first link controller stopped before a test because it selected a crate by name where the registry held several builds. The corrected link reused the exact dependency from the candidate's compiler command. The first Journal suite passed 22 tests and lacked the pinned signing test fixture for the authenticated-context case. All 23 passed with the exact fixture present. The rewind control linked after the compiler sandbox was given access to its already-built library. The fixture binds to a specific Git blob in the candidate and is restored separately from that commit. [Reproduction archive](evidence/creation181/archive-index.json)

The exact combined Store unit executable also passed all nine Journal tests on local ext4, including the 72 configured process exits and four injected operational errors. The test scope recorded a peak of 45,056 bytes and closed empty. This process diagnostic used the same storage reserves as Stage 177's diagnostic profile. The full physical release qualification and device-level persistence evidence remain open. [Ext4 admission](evidence/creation181/ext4-admission.json) · [Ext4 result](evidence/creation181/ext4-result.json)

The qualification candidate remains PR 44. The release ledger records 15 completed tasks out of 52. [Readiness ledger](readiness.md)
