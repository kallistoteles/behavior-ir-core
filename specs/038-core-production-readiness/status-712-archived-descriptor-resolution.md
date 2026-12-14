# Exact archived field descriptor resolution

The archived field descriptor implementation can be checked on the same Rust tree as Stage 711, `78f584bffd3b976c95b6433880b72e81a4ca5f90`. The correspondence covers all eight stored descriptor variants, including catalog category checks, scalar eligibility and arbitrarily nested option descriptors in the represented Rust model. If the inner descriptor fails, that diagnostic survives the outer option. An outer option refuses an already resolved option.

Five new and 105 reused proof roots pass in a fresh Lean kernel. The replay proof combines the established canonical hash parser with the same type catalog lookup relation used by the catalog proof. It uses explicit contracts for that lookup, identifier validation, and cloning the accepted enum or nominal type. The initial extraction reached an internal translator error at the derived Rust clone. The repeat supplied a clone boundary while retaining strict extraction of the resolver and scalar eligibility check. The kernel rejected a substituted proof and a model that refuses a present enum.

The exact same optimized Rust library gives the expected results across 1,928 full public record observations. The 172 new cases exercise required, present optional and absent optional values for every scalar type, valid nested options that must be refused, malformed hashes, incorrect catalog categories and identifier errors. The preexisting 1,756 outputs remain byte-identical. The six existing suites with 74 tests already passed on this Rust tree.

The production assessment now points to the exact candidate that passed canonical quality, resident latency, guest interruption tests and static packaging. Archive JSON shape, command declaration hashing, scalar type coverage, typed intent construction, complete production correspondence and intended-device durability remain open.

[Evidence manifest](evidence/archive-descriptor712/archive-index.json) · [Packet verifier](evidence/archive-descriptor712/verify_packet.py) · [Production readiness assessment](readiness.md)
