# Stage 226 — Admission extraction on the release candidate

Charon extracted the complete configured `behavior_core::admit::admit_wire` graph directly from runtime commit `92376ff45bd1af663613ea731f96867998e3df04`. The actual root and 681 local bodies are structured. The acquisition binds 18 embedded Rust source files to the exact candidate bytes and records 1239 function declarations. It uses the pinned analysis compiler with the Aeneas preset, promoted input, type and borrow checks enabled, and empty include, exclusion and opacity overrides. [Audit](evidence/current-admission226/audit.json) · [Receipts and reproducible commands](evidence/current-admission226/archive-index.json)

The extraction completed in 166.56 seconds. The complete 265,913,272-byte intermediate file is hash-pinned and its compressed copy has a verified full decompression round trip. The original, compressed copy and strict-translation input remain in the owned data workspace. The public packet carries their identities, tool inputs and logs.

## Translating the exact current graph

The strict translation exits 2 after 8 primary diagnostics and 6 wrapper messages. It emits 0 files. The emitted graph contains the retained associated-type constraint on `Iterator::cloned`. The report identifies 7 mixed recursive groups. They include recursive expression formatting, derived-reference collection, recursive Serde serialization, expression cloning, binding renaming and derived-signature lookup. The audit preserves each reported declaration and source location. The current run also reports five early-return sites in loop bodies.

| Current translator diagnostic | Occurrences |
| --- | ---: |
| Early returns inside of loops are not supported yet | 4 |
| Detected groups of mixed mutually recursive definitions (such as a type mutually recursive with a function, or a function mutually recursive with a trait implementation): | 1 |
| Internal error: please file an issue | 1 |
| Mixed declaration groups (which contain both type and function declarations or functions and traits, for instance) are not supported yet: [967, 965, 734, 533, 604, 1172, 1332, 534, 605, 1173, 1333] | 1 |
| Returns inside of nested loops are not supported yet | 1 |

## Comparison with the earlier private graph

The later translator successfully produces five files for the exact saved string smoke test. On the full 245,781,953-byte private099 graph, it exits 2 and emits no files. The 87 primary messages and their source locations match the previous translator's multiset exactly. The 174 follow-on messages match by text, location and function. Both record 1,266 prepasses. The function progress counters differ because they are observations before failure. The smoke-test improvement therefore yields no diagnostic reduction on this historical whole-root input. This historical graph has 12 different and six byte-identical local files compared with the current source, so its messages are separately scoped. [Historical source and graph context](status-099.md) · [String smoke precedent](status-105.md)

The first retryable setup failures were a missing GMP library in the isolated translator environment and a host shell mismatch in the linker wrapper. The successful extraction and bounded translations use pinned library paths and the pinned shell. Their prior terminal logs are retained.

Acquiring the graph establishes the actual subject for translation and proof. P1 still requires Rust-to-Lean refinement, complete foreign library models and semantic admission equivalence. The native candidate previously measured 62.10 ms as its highest resident p95 on guest ext4. [Current release disposition](status-225-current-candidate-acceptance.md)
