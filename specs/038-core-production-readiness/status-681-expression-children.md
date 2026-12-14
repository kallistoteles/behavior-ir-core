# Exact expression and query child order in verification

The detached trial `658ba73ee9baf1c8db787042f1f94d965dccd2c9` starts from the ordered verification traversal trial `efe2bfcd169ecfbd61d65ebecdc11b186ab39a23`. Its expression owner constructs the same direct child vectors with explicit pushes. The earlier capture of the unchanged owner stops on erased borrow regions. Isolating fixed-arity construction reaches the library's missing iterator collection model. Expressing Boolean vector traversal as an ordered Rust loop allows strict extraction of both child selectors and their actual recursive verifier caller on the same tree.

The independent child model covers every expression shape. Query selection yields an empty predicate list. A filter appends its predicate to the base predicates. A set operation visits the left query before the right query. A fold visits its query predicates before its body. The query and expression theorems use stated capacity bounds and two explicit collection laws for borrowed vector iteration and ordered vector extension.

The joined proof checks the first part of the actual `complete_facts` function. It starts with the exact selected child sequence, evaluates those children in order, threads the diagnostic and appends their facts before the parent transfer. Six theorem roots replay in a fresh Lean kernel. The substituted proof is rejected, and swapping a filter's predicate ahead of its base predicates makes the correspondence proof fail.

The previous owner and both isolated construction trials agree byte for byte on 39 structural child observations. The matrix includes each expression shape, empty and repeated inputs, nested predicates, all three set operations and all six folds. All 24 tests in the existing soundness regression, closure and command Safety suites pass on the joined source trial.

The explicit library laws and the semantics of the complete parent transfer still require source correspondence. The performance-qualified tree remains `f991097c41674442399c5141b2b660d536ddb47b`. This trial has a scoped correctness and compatibility result. The production task count remains 15 complete and 37 open. [Production readiness assessment](readiness.md)

[Evidence manifest](evidence/expression-children681/archive-index.json) · [Packet verifier](evidence/expression-children681/verify_packet.py)
