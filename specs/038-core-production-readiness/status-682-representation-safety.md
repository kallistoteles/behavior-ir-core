# Ordered representation verification and diagnostic results

The detached Rust trial `158c995bd9e3cc06a19cb88d99e3bd9e57f3bd1a` starts from `658ba73ee9baf1c8db787042f1f94d965dccd2c9`. Its only additional Rust change expresses the existing `representation_safety` result as a match on the optional diagnostic. The previous higher-order expression translated to Lean with an incompatible constructor-call signature. The explicit match compiles in the strict extraction with the already proved loop monotonicity lemma.

The checked caller constructs the derived fact table by walking the admitted module's evaluation order. Each computed entry retains both its bounds and its diagnostic. Recursive expression analysis preserves an existing diagnostic on every successful return. A parent's result conversion retains the diagnostic returned by its child analysis. The outer verifier accepts a successful computation exactly when it returns no diagnostic, and otherwise returns the exact reported message.

Ten proof roots replay in a fresh Lean kernel on the same extracted Rust tree. The kernel rejects the substituted theorem body, and the unchanged correspondence proof rejects a model that swaps success and refusal. The ordered result theorem uses the explicit child collection laws and finite capacity premise. Remaining primitive and numerical transfer contracts retain their recorded dependencies.

The previous and new Rust trials produce byte-identical native verdicts, derived facts and evaluation order across 14 directed cases. The matrix places dependencies after callers in the input as well as in reverse declaration order, and checks safe and unbounded folds, successful and refused dependencies, and a comparison with a refused child. The exact new trial also passes all 24 existing native verification tests.

The evidence establishes ordering and diagnostic propagation through the actual public representation check. A complete independent arithmetic bound relation and production qualification remain open. The measured runtime remains `f991097c41674442399c5141b2b660d536ddb47b`, and the task ledger records 15 complete and 37 open. [Production readiness assessment](readiness.md)

[Evidence manifest](evidence/representation-safety682/archive-index.json) · [Packet verifier](evidence/representation-safety682/verify_packet.py)
