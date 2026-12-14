# Exact archived scalar type coverage

The Rust trial `0b707240ff4df0d2bace2b7ce749e1b2a3a28a97` first compares the number of types in the catalog and in the set of references. It then checks each catalog key in the reference set. The earlier check copied the keys into a temporary B-tree set. The original implementation hit an associated-type limitation during strict extraction of the generic iterator adapter. The direct loop passed strict extraction.

Thirteen new and 110 reused proof roots pass in a fresh Lean kernel. The source-bound proof derives set equality from equal cardinality and inclusion, under the named Rust collection contracts for counts, iteration and membership. It also proves that an accepted declaration scan has a catalog containing exactly the scalar identities referenced by the decoded fields, including references inside one optional layer. The proof uses the same lookup relation as the catalog and descriptor proofs. The kernel rejected a substituted proof and a model that checks cardinality alone.

Separate optimized Rust builds agree across 2,030 public record observations. The matrix preserves 245 acceptances and 1,785 refusals on the text, owned and borrowed paths. The 102 added observations cover catalogs up to 128 types, repeated uses, optional values, unused entries, missing entries, and the priority of declaration errors. All 74 tests across six existing suites passed on the exact trial. Transition latency has yet to be measured for this source change.

The remaining archive obligations include closed JSON shape, exact command declaration hashing and typed intent construction. The combined candidate's production correspondence and intended-device durability remain open.

[Review patch](evidence/archive-coverage713/archived-type-coverage.patch) · [Evidence manifest](evidence/archive-coverage713/archive-index.json) · [Packet verifier](evidence/archive-coverage713/verify_packet.py) · [Production readiness assessment](readiness.md)
