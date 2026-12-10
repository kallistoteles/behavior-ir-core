# Stage 173 — Exact global count at its boundary

The selected Stage 160 release preserved decisions and original evidence for the prepared global rule `count(Select Child) <= limit`. The two file-backed Session runs covered 12 consecutive operations each, starting at populations of 2 and 256 total entities. The configured child limits were 2 and 129 respectively. [Frozen schedule](evidence/count173/schedule.json) · [Independent audit](evidence/count173/audit.json)

| Result | Two runs combined |
| --- | ---: |
| Complete products equal to the reference | 24 |
| Accepted events, with exact journal linkage | 18 |
| Refusals one above the cap | 4 |
| Refusals for an already-used child identity with spare capacity | 2 |
| Exact ordered parent membership observations | 22 |
| Previously delivered replies recovered in fresh processes without appending | 6 |

Creation at the cap passed. A change to a child's phase at the cap preserved membership. Removal fell back to the ordinary path and freed capacity. A refused creation left the new identity available, while removal left the actual child's identity used. In each arm a newly established Session continued after the sixth operation. A later fresh process recovered an above-cap refusal, the lifetime-identity refusal, and the final accepted reply from the exact published head. [Archived observations and process receipts](evidence/count173/archive-index.json)

The file-backed arm compared all eight original product fields with a reopened reference Store. The reference additionally reproduced every inner decision through `record::reproduce_observed_with` with real `StoreFacts` at the exact parent and no prepared parent. The independent Python audit recomputed the fixture's states, precise refusal reasons, lifetime-identity observations, ordered query members and canonical event links. The early used-ID refusal had no count read. The other 22 decisions retained the complete ordered member observation from the parent, including decisions based on the child's proposed count. [Audit and native artifacts](evidence/count173/files.json.gz)

## Source and mathematical scope

The exact prepared method uses the size of the selected parent universe and checked increments for newly created identities of that type. An overlapping identity makes the method return to the ordinary path. Its caller gates the shortcut on a plain Select and no removals and still records the original parent member observation. The verbatim method body passed 24,576 finite checks in an isolated Rust harness with the native collection operations and a small constructed world shape. Compiled controls removing the identity collision check and the type filter failed at the expected count assertion. [Pinned native source](https://github.com/kallistoteles/behavior-ir-core/blob/29bc261f80842fdfe0000680573b19db0a382d52/crates/behavior-core/src/eval/prepared.rs) · [Native receipt](evidence/count173/primitive.json)

Five Lean roots establish the helper laws for a distinct, disjoint list of additions, checked increments under an abstract word limit, no growth on a duplicate key, and the exact boundary comparison. Fresh expected types passed, and the duplicate-growth and unchecked-overflow false claims failed. Full refinement from the admitted Rust program and representation to this model, and the general evaluator and Session obligations, remain open. [Cardinality model](evidence/count173/Cardinality.lean) · [Proof receipt](evidence/count173/proof.json) · [Correspondence requirements](contracts/correspondence.md)

The native runs used the exact file-backed release build with bounded tmpfs storage. Physical filesystem acceptance, production latency qualification and the complete release gate remain open. [Release build](status-165-exact-source-resident-matrix.md) · [Archive verifier](evidence/count173/verify-archive.py)

A clean rebuild of the diagnostic driver from the published archive relinked the exact release libraries. The two fresh runs reproduced all 122 retained journal, response and observation files byte for byte. Fresh Lean and Rust primitive checks also reproduced their expected results. [Reproduction receipt](evidence/count173/published-reproduction.json) · [Product comparator](evidence/count173/compare-replay.py)
