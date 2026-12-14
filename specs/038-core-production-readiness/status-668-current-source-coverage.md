# Source inventory for the qualified Core candidate

The inventory now records the exact Rust tree `f991097c41674442399c5141b2b660d536ddb47b` used for the resident latency and Journal recovery measurements. It refreshes 25 changed source files, including both invocation owners, and retains the original 15 families, 19 schemas and eight observation categories. The historical inventory remains available separately.

The optimized endpoint build's compiler dependency records list 70 Rust source paths across Core, Store and Verify. Every path matches the refreshed inventory. The 71st inventory entry is the optional validation-work module. Eight JSON files embedded by Store are also bound to the exact release tree. This establishes what the default optimized build compiled for these three crates. Per-construct behavioral conformance and formal coverage remain open.

The inventory collector reads the actual `module_decoders!` invocation through the Rust AST and preserves the five ordered version and profile pairs. Five collector tests pass. The original source and a comment-only change are accepted. Six altered-source controls reject changed profiles, changed order, a missing version, a changed version value, an extra profile variant and conflicting declarations. The historic literal-table representation is also accepted.

The measured candidate and the research branch differ in 36 product file entries. The published packet binds the inventory to the exact measured candidate and preserves the research branch source. The packet contains the compressed inventory, the collector sources, the pinned inputs, the compiler's dependency records and a standalone verifier.

[Evidence index](evidence/current-source-coverage668/archive-index.json) · [Receipt verifier](evidence/current-source-coverage668/verify_packet.py)
