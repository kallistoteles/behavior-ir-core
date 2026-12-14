# Exact archived type catalog traversal

The exact Rust trial `da7d24a1f51da006e600e07d72203617937c3576` visits the stored type descriptors in index order. Each step uses the separately verified enum or nominal decoder. It obtains the validated type identity, checks the previous identity and inserts the type only when the catalog order permits it. The first refusal retains its original diagnostic.

Nineteen new and 74 reused roots pass in a fresh Lean kernel. The source-bound correspondence derives the exact catalog and first refusal for every represented list. The accepted catalog has strictly ascending, unique hash keys and one distinct name per accepted descriptor. Its type map and name set have exactly the entries derived by the traversal. The theorem supplies the previously open catalog stage to archived replay. It uses explicit contracts for Rust byte-array comparison, map and set operations, references to the accepted type information, and the established lower-level descriptor operations. Both a substituted proof and a reversed order model are rejected.

Separate optimized Rust builds agree across 1,664 public observations, including 76 additional catalog cases. These cover every ordering of a mixed four-type catalog, catalogs up to 128 entries, duplicate names and the first diagnostic when several positions are invalid. The full matrix preserves 169 acceptances and 1,495 refusals. All 74 existing tests pass across six command, record and replay suites.

The Rust trial and proof cover the type catalog through archived replay. The remaining archive obligations include closed JSON shape, command declarations and typed intent construction. Full production qualification remains open.

[Review patch](evidence/archive-catalog710/archived-type-catalog.patch) · [Evidence manifest](evidence/archive-catalog710/archive-index.json) · [Packet verifier](evidence/archive-catalog710/verify_packet.py) · [Production readiness assessment](readiness.md)
