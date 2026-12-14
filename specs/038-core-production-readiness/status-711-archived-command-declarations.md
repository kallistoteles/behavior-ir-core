# Exact archived command declaration replay

The Rust trial tree `78f584bffd3b976c95b6433880b72e81a4ca5f90` validates stored command declarations and their fields in encounter order. Each field checks its name and position before resolving its type. Each declaration checks for name conflicts, computes its identity from the accepted fields, then checks the stored identity and canonical hash order. The scalar type usage check runs after the last declaration. The trial keeps the first refusal and its diagnostic.

Twelve new and 93 reused roots pass in a fresh Lean kernel. The source-bound correspondence covers both iterator loops, their complete results and the first refusal, including the distinction between an immediate failure and a final type coverage failure. The archive replay composition uses the same proved canonical hash parser for type and declaration identities. It retains explicit contracts for descriptor resolution, command declaration hashing, scalar type coverage and standard library operations. Both a substituted proof and a reversed field order model are rejected.

Separate optimized Rust builds agree across 1,756 full public observations through the text, owned and borrowed paths. The 92 added cases include ordering, duplicate names, conflicts with type names, descriptor lookup, type usage and compound failures. The full matrix preserves 177 acceptances and 1,579 refusals. All 74 existing tests pass across six command, record and replay suites.

The remaining archive correspondence includes closed JSON shape, descriptor resolution, typed intent construction, and the lower-level hash and coverage contracts used here. Intended-device durability and full production qualification remain open.

[Review patch](evidence/archive-declarations711/archived-command-declarations.patch) · [Evidence manifest](evidence/archive-declarations711/archive-index.json) · [Packet verifier](evidence/archive-declarations711/verify_packet.py) · [Production readiness assessment](readiness.md)
