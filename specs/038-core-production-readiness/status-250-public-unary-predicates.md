# Stage 250 — Public unary predicates

The Stage 245 emitted public operator checker now has exact typing laws for `Not`, `IsNone`, `IsSome` and `In` over all represented operand lists and every membership count. The proof checks the exact-domain preflight, operand count, positional access, operand tag, original typed error and successful Boolean type with one `Keep` conversion. [Source-bound Lean laws](evidence/public-unary-predicates250/PublicUnaryPredicate.lean) · [Emitted public root](status-245-public-operator-typing.md)

| Operator | Successful operand requirements |
| --- | --- |
| `Not` | One Boolean operand |
| `IsNone`, `IsSome` | One Option operand |
| `In` | One permitted operand and a nonzero membership count |

For `In`, a top-level exact operand is refused by the exact preflight. With no such operand, arity is checked first. A valid arity and zero membership count produce `EmptyIn` before the general operand-tag check. This distinguishes the two original errors even when the operand tag would also be refused.

A fresh default Lean kernel accepts three theorem roots and their 5,919-declaration closure. It rejects a deliberately substituted proof term. The ordinary generated selector satisfies the empty-membership lemma. Changing only its `EmptyIn` branch to `TypeMismatch` causes the same lemma to fail. The theorems use the published value-level library models. Other typing rules, whole admission, broader source correspondence and deployment qualification retain their separate requirements. [Receipts](evidence/public-unary-predicates250/audit.json) · [Evidence index](evidence/public-unary-predicates250/archive-index.json)
