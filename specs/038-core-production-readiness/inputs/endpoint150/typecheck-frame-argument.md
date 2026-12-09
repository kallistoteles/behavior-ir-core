# Preserving operator admission during the stack-frame split

The type checker now dispatches operators before entering the non-operator matcher. The ordinary operator path finishes visiting all children before calling the function that builds the typed parent. The source check compares the moved bodies, including operand order, error collection, conversion selection, node construction and the three guarded operator branches. It rejects source changes that reverse the operands or change the arity of negation. [Source check](../../evidence/endpoint150/typecheck-frame.json)

## Scope of the source argument

Consider the typed expression and the ordered diagnostics produced by checking one wire expression in a fixed admission context. For a finite tree, assume both executions return and the imported library operations satisfy their specified behavior.

For non-operators, the same source branches and recursive calls run under the same context. The new partition dispatches the same wire expression, so the non-operator matcher cannot receive an operator.

For an operator, set-algebra refusal, the relational check and query argument for count, and refusal of nonlocal predicates keep their original precedence. For every other operator, the checker visits all operands in input order. If a child fails, the loop still checks subsequent siblings and suppresses construction of the parent. By induction on each smaller operand, the typed children and ordered diagnostics agree. If all children succeed, the same conversion and construction body receives the same operands, operator and source location. It produces the same typed expression, diagnostics and node identity.

This argument covers the frame split in the pinned source pair. The native deep-builder test is needed to check the practical stack behavior. General admission correspondence P1 still requires a checked connection to the complete native acquisition, including the imported operations and compiler representation.

To rerun the source check, extract `crates/behavior-core/src/admit/typecheck.rs` at CI baseline commit `38464d34e221d24aacef731201e3a048d5e5bdd2` and clean commit `1cdf9fab7eca2e875fbcd97a9a14f1e48109ebe1`. Run `python3 typecheck_frame.py BASELINE_TYPECHECK_RS CANDIDATE_TYPECHECK_RS`. The checker verifies both source hashes before comparing the code and running its two mutation controls.
