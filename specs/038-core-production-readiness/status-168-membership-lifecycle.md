# Stage 168 — Query membership across the lifecycle

The exact file-backed release build exercised all eight actions in the LD8 fixture with 2 and 256 starting objects. All 48 complete observations matched an ordinary reference Store reopened from its separate in-memory backend before every request. An independent fixture model also matched every complete post-state and the exact positions of all accepted and refused operations.

## What changed during the sequence

The frozen 24-step schedule exercises create, activate, finish, stop, reopen and removal. The initial active child blocks stopping its parent. After the child becomes terminal, stopping succeeds. A stopped parent blocks activation and new children. Removing the last matching child permits a later stop. Adding a new active child blocks it again. The sequence deletes both tested parent-child pairs and ends with a stop request for a removed parent. The two-object journal ends with an empty state. The larger journal retains the 254 unrelated entities with their original values. [Frozen schedule](evidence/lifecycle168/schedule.json) · [Independent model states](evidence/lifecycle168/predicted-states.json.gz)

| Starting objects | Accepted events | Noncommitting replies | Exact replies recovered in a fresh process |
| ---: | ---: | ---: | ---: |
| 2 | 18 | 6 | 3 |
| 256 | 18 | 6 | 3 |

Each run covers all eight original products, including actual commit arguments and transition record where applicable and unchanged null fields for the six noncommitting operations. In each population, five refusals are evaluated `DENY` decisions. The removed-parent request is a pre-evaluation `INVALID_BINDING` at `bindings.p` with `UNKNOWN_BINDING`. The external Safety snapshot checker returned `Valid` in all 48 comparisons. [Native results and recovery receipts](evidence/lifecycle168/result.json.gz) · [Independent audit](evidence/lifecycle168/audit.json.gz)

Each new process recovered the initial guard denial, the final accepted event's reply, and the final missing-binding reply. The earlier guard denial still reproduced exactly at the later head. All six recovered replies matched their originally delivered bytes, and the head stayed at event 18 for each journal. Within the fresh processes the individual recovery observations were 76–79 ms for 2 starting objects and 1.61–1.84 s for 256. [Process evidence](evidence/lifecycle168/process-evidence.tar.gz) · [Recovery manifests](evidence/lifecycle168/retained-files.json.gz)

## Evidence boundary

The measurement driver links the Stage 165 release libraries, while its reference path starts each request with a cold Store validation cache. The separate Python model derives fixture states from the operation schedule and checks native bytes, history identities, accepted events and the distinctions between evaluation and binding errors. Its control adds an unreferenced Open parent to both sides of one retained observation pair and recomputes both digests. The equality check still passes and the independent post-state check rejects the error. This control changes retained evidence in a copy. [Driver and verification source](evidence/lifecycle168/driver.tar.gz) · [Build binding](evidence/lifecycle168/build.json.gz) · [Oracle control](evidence/lifecycle168/control.json)

The 242 retained files include the complete resident and reference observation pairs. The file manifest and chunk index permit checking the assembled XZ archive before extraction. Production qualification remains open for the complete language and mathematical P1–P8 roots, authority and release composition, and the physical ext4 workload and durability gates. These are bounded tmpfs results for the LD8 fixture. [Archive index](evidence/lifecycle168/retained-products-index.json) · [Archive verifier](evidence/lifecycle168/verify-archive.py) · [Correspondence requirements](contracts/correspondence.md) · [Physical admission](evidence/resident165/admission.json)
