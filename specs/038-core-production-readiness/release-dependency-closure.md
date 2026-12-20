# Dependency closure on the frozen Core candidate

The checked Rust source is commit `42003d56d72d38ef83177634b52a956372626cd4`
and tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. The packet binds the
Core and Store compiler extracts to that source and checks all 24 expression
tags against their declarations.

The optimized Core and Store guards recurse over every scalar operand, even
when ordinary execution short-circuits. They require a bound name for a row
read. Derived calls check argument binding and arity, prevent recursive
reentry, check the selected body, and remove the active marker when that
check returns. The Store's local-only route rejects modules with any global
invariant. Core's prepared route permits boolean literals and
`count(select Entity) <= IntLiteral` as global forms. Templates use the
stricter scalar check. Both gates identify synthesized reference constraints
by their reference marker. The reference checks themselves have separate
evidence and proof obligations.

The independent Lean model uses a finite resolved call tree. Its five checked
statements establish exact alias projection, equality of the model's result
and ordered observations on equal bound inputs, exclusion of nested external
dependencies, exclusion of nested calls in retained scalar templates, and
preservation of the ordered row results when untouched rows are reused.
The replay rejected a substituted theorem proof.

The checker refused ten altered compiler captures. They include an omitted
binary operand, an unbound derived argument, recursive reentry, a filtered
global count admitted as direct selection, and a global obligation ignored
by a local route. The separate Rust source control ran the existing nested
derived test on three actual builds. The frozen source and a comment-only
edit passed. A change that omitted the existence dependency failed on the
0.7 three-level case.

Sixty-two standard native test executions passed, including 45 Store
incremental checks and the default derived state property test. Six existing
opt-in entries were ignored by these standard invocations. The premise for
the model is the exact relation between bound row inputs before and after the
edit. Full native operand and memo semantics, synthesized reference
validation, container relations and composition into P3 remain open.
[Correspondence requirements](contracts/correspondence.md)

## Retained replay and ordinary fallback

The compiled Store and Core checks connect the dependency predicates to the
ordinary evaluator and the cached result. An unsupported module receives no
prepared snapshot. When neither dependency predicate admits incremental
carry, an applied commit receives no carry and cannot install its child
as a validated cache entry. Historical rederivation reads the full
snapshot and calls archived reproduction directly.

Current rederivation with a prepared parent can reuse the checked evaluation
only after comparing the validation profile, private epoch, module identity,
and remembered request. Creation rereads the provider's history fact even
when those checks would otherwise permit reuse. Every selected evaluation
still passes the comparison of the complete original record.

The checker inspected 667 reachable normal-return compiler blocks and
rejected 12 changed routes, including omitted creation, epoch, module,
request, profile, and record-comparison checks. In a separate creation
fixture, the ordinary and prepared routes each read the current history
fact once. Both prepared runs, with and without a retained result, matched
ordinary reproduction when the ID was unused. They also returned its exact
error when the ID was already used or the fact was unavailable. The two
targeted native tests passed.

The checked calls retain the native dependency predicates, representation
relations, history-provider correctness, and JSON comparison as proof
boundaries. Whole P3 remains open. [Production release acceptance](release-acceptance.md)

    python3 -B verify-retained-fallback.py retained-fallback-evidence.tar.xz retained-fallback-evidence.json

[Verifier](evidence/release-retained-fallback/verify-retained-fallback.py) · [Evidence archive](evidence/release-retained-fallback/retained-fallback-evidence.tar.xz) · [Evidence index](evidence/release-retained-fallback/retained-fallback-evidence.json)

## Reproduce the checks

Verify the archive against the manifest and extract it to a new directory.
The checker reads the archived compiler extracts. Use Lean 4.36.0-rc2 with
the compiler commit in the manifest.

```sh
python3 -B native/verify_dependency.py
python3 -B native/lean/reproduce.py --lean /path/to/lean
```

The packet contains the pinned compiler commands, the source-control driver
and the native test commands and receipts. [Evidence manifest](evidence/release-dependency-closure/dependency-evidence.json) · [Replay archive](evidence/release-dependency-closure/dependency-evidence.tar.xz)
