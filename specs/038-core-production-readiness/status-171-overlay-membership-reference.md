# Stage 171 — Row overlay and complete membership checks

The retained local overlay matched the complete rebuilt view on all 26 eligible transitions in the 2-object and 256-object lifecycle fixtures. The complete native facts agreed with independently expected membership, Select order, incoming references and historical identity use at all 38 prefixes. Two deliberately faulty builds were rejected.

## Which production boundary was checked

The driver compiles the original `Candidate`, `SeedFacts`, `SnapshotFacts`, and locality guard bodies against the actual Core and Store types and libraries from the selected file-backed build. The journals are copies of the immutable Stage 168 records. The independent recheck resolves both the journals and the predicted snapshots through the prior published archive. The test also pins the native guard that excludes removal and migration records before creating local carry evidence. [Native source and dependencies](evidence/view171/build.json.gz) · [Independent model binding](evidence/view171/model-binding.json) · [Frozen LD8 sequence](status-168-membership-lifecycle.md)

The local overlay resolves a changed row before its parent row and exposes only changed rows to the local validator. It returns explicit errors for lifetime queries, incoming references and general query membership. Those observations use the appropriate full or historical provider. The complete view uses the original normalized `Select(Child)` query node. The check compares the ordered members and reconstructs incoming references from the owning fields rather than trusting the stored reference index. [Native driver and extracted bodies](evidence/view171/reproduction.tar.gz)

| Starting objects | Complete prefixes | Nonremoval overlays | Removal boundaries |
| ---: | ---: | ---: | ---: |
| 2 | 19 | 13 | 5 |
| 256 | 19 | 13 | 5 |

Each complete prefix checks live membership, inverse owner edges, row contents, and lifetime identity. Once a row is deleted, it stays absent from Select and live membership while the historical provider still reports that its ID was used. At each eligible transition the local overlay agrees with the complete view on all fixture keys and four field lookups, including a missing field. The independent audit compared 5,092 full-view key observations and 3,484 local-overlay key observations across those prefixes. All journal files remain byte-identical. [Native process outcomes](evidence/view171/result.json.gz) · [Independent recheck](evidence/view171/audit.json)

## Mathematical result and limits

Six Lean roots cover ordered overwrite semantics, preserved absence, field shadowing, and exact ordered selection and incoming-edge membership over complete equivalent rows. An independent expected-type import passed, while the parent-first lookup claim failed. The compiled parent-first variant likewise returned the obsolete Active row after `finish` at position 1. The compiled reference mutant dropped the original incoming edge at position 0. [Lean contract](evidence/view171/Overlay.lean) · [Proof receipt](evidence/view171/proof.json)

The mathematical statements assume the complete ordered key set and exact owner projection. The compiled comparisons exercise those inputs on the two LD8 histories. Universal refinement of the native map and reference construction, all expression dependencies and complete P3 composition remain open. The first adapter compile used the wrong include path and produced no executable. The corrected driver ran in an isolated tmpfs scope. Physical qualification continues to require the frozen release workload and storage profile. [Compiled artifacts and initial failure](evidence/view171/reproduction.tar.gz) · [Correspondence requirements](contracts/correspondence.md) · [Physical admission](evidence/resident165/admission.json)
