# Stage 167 — Profile and policy invalidation

The exact file-backed release build revalidated resident work when the semantic profile changed and refused to use a same-state history from a store governed by a different evidence policy. A fresh process also replayed an older build's journal and returned the exact original reply.

## Semantic profile and retained validation

The test starts at a single genesis with two entities and invokes `finish` without committing. The two admitted programs have identical schemas, declarations, guards and effects. The independent audit matched their wire bodies after removing the IR version and empty fields carried by the command profile. This isolates the `CommandIntents` / `Legacy` change. Exact reply and bundle products match between the resident and fresh Store for each individual profile. [Canonical programs and products](evidence/invalidation167/retained-products-index.json) · [Independent audit](evidence/invalidation167/audit.json.gz)

| Invocation at the same history | Full membership enumeration calls |
| --- | ---: |
| Original profile after validated creation | 0 |
| Original profile again | 0 |
| Change to Legacy profile | 2 |
| Legacy profile again | 0 |
| Return to original profile | 2 |
| Fresh Store using the Legacy profile | 2 |
| Fresh Store using the original profile | 2 |

The driver counts actual calls to the delegated Backend `keys_at`. Store creation installs an initial validation entry, so the first invocation is warm. The fresh `Store::open` cases supply the cold comparison. Switching the profile caused the same membership work as a cold Store even though the history stayed identical. The scoped evidence tracks this validation path and compares complete replies and bundles. It leaves the universal P3 argument for dependency completeness and preservation open. [Native driver and comparator](evidence/invalidation167/driver.tar.gz) · [P3 contract](contracts/correspondence.md)

## Evidence policy and archived history

Two stores were initialized from identical typed seeds under `none` and `commit_authorization` policies. The audit independently recomputed both canonical policy and genesis hashes. The state identity matched and the store and genesis identities differed. The strict store refused establishment from the permissive origin with `SESSION_HISTORY_MISMATCH`. Its own origin established successfully, then the write without authorization context returned `CONTEXT_REQUIRED`. It retained recovery support, but a fresh process could neither deliver an accepted reply nor retry successfully without the same required context. The strict journal remained at genesis. This control uses a strict policy fixture with no trusted signers. [Policy and restart results](evidence/invalidation167/audit.json.gz)

The fresh-process archive check copies the actual Stage 152 journal created by the Stage 145 build. Published receipts bind the original and receiving Store libraries to distinct SHA-256 digests. The receiving build revalidated the nine-event prefix and delivered the archived 104,332-byte response in 1.38 s with all 12 journal product files unchanged. The separate refusal case changed only the admitted program in a copy of the original operation's support to the Legacy profile. Recovery returned `SESSION_OPERATION_PROVENANCE_INVALID`, with no reply or event append. These results cover compatibility and a provenance refusal across the tested build and profile combinations. Independent deployment release authority and complete actual-source correspondence remain open. [Historical and receiving build binding](evidence/invalidation167/cross-release.json) · [Process and refusal receipts](evidence/invalidation167/process-evidence.tar.gz)

## Evidence scope

The driver links the Stage 165 file-backed candidate at commit `29bc261f80842fdfe0000680573b19db0a382d52` and uses bounded isolated tmpfs. The final expected-error helper looked for its receipt under the previous stage's directory and stopped the supervisor after the current native process had already returned the expected error. The independent audit checked the correct receipt, refusal message and retained products without rerunning the case. Its report preserves that distinction. [Build binding](evidence/invalidation167/subject.json.gz) · [Profile](evidence/invalidation167/profile.json) · [Expected products](evidence/invalidation167/expected.json.gz)

The five archive chunks contain 42 files. The archive index fixes reconstruction order and the verification script checks every retained file. Physical ext4 performance and durability, broader work invalidation, the authority and source-proof roots, and independent production closeout remain required. [Archive index](evidence/invalidation167/retained-products-index.json) · [Archive verifier](evidence/invalidation167/verify-archive.py) · [Physical admission](evidence/resident165/admission.json)
