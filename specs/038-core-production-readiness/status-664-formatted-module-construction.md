# Exact module construction on the formatted Rust candidate

The actual Rust candidate is commit `99f2e724b1f12222a1bbc53a0d779a8625e4dcf5`, tree `f991097c41674442399c5141b2b660d536ddb47b`. It applies the three formatting changes found by the unchanged canonical gate. The fresh source extraction retains every generated Lean definition from Stage 662 after normalizing the package name and relocated source coordinates. The mounted Lean package compiled again on this exact candidate.

The proof of `build_module` connects the actual Rust phases to the returned module under explicit contracts for the behavior phases, collections, hash encoders and cache initialization. It checks all ten identity-table traversals in their actual order. Both invariant registries share the historical invariant tag. The constraint traversal includes explicit constraints and omits synthesized reference constraints from the identity table. The construction proof selects the specified profile's hash and preserves the exact product, location maps and diagnostic path. A separate theorem establishes refusal before hashing when diagnostics remain. The public `admit_wire` proof uses this construction theorem directly.

Nineteen roots replay in a fresh Lean kernel against the formatted tree. The kernel refuses a substituted proof for the public entry. Separately linked release observers preserve all 35 full module observations and 474 identities, 18 action-domain observations, and the larger frozen admission corpora. The 41 focused native tests and release Clippy pass on the formatted tree.

The full canonical test run and subsequent exact-candidate resident measurement have their own bounded profiles. The frozen resident contract keeps p95 ≤ 65 ms per workload cell. Complete semantic discharge of the recorded behavior and encoder contracts, Session composition and deployment-device qualification remain open.

[Evidence index](evidence/formatted-module-construction664/archive-index.json) · [Receipt verifier](evidence/formatted-module-construction664/verify_packet.py)
