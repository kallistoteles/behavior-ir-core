# Checkpoint103: Unicode composition of the decimal helpers

2026-12-06 UTC. **Core is not production ready.** This is partial T007/T012/T039
proof progress. The full objective remains15 checked /37 open tasks. Production
Rust, native quality and measured latency are unchanged.

## Result

Four independently frozen propositions now compile and pass exact-type/axiom
auditing and fresh default-kernel replay. They compose the unchanged generated099
helpers and concrete101 read models with the actual Unicode encoder facts100.

| Proposition | Established conclusion |
|---|---|
| First-byte classification | Every UTF-8 first byte satisfies the read model's ASCII-or-leading-byte boundary test. |
| Encoded-prefix boundary | Every encoded character-list prefix ends on a valid modeled string boundary, including the empty prefix and the complete string. |
| Unsigned helper | For every represented Unicode character list, the generated helper succeeds and returns exactly the input with one leading ASCII minus removed, when present. |
| Parts helper | For every represented Unicode character list, the generated helper's complete projected result is exactly the prefix and optional suffix at the first ASCII dot; absence and empty/repeated delimiters are included. |

The representation premise states that the input byte view is the exact encoding
of the input character list. Output success, boundary checks and output bytes are
conclusions. There is no assumption that the helper has already succeeded.
The domain is arbitrary represented Unicode, subject to the existing `Str`
length bound; it is not restricted to ASCII or finite examples.

The [typed specification](inputs/Utf8HelperSpec103.lean),
[initial proof stubs](inputs/Utf8Helpers103Red.lean) and
[root catalog](inputs/utf8-helpers103-roots.json) were frozen before implementation.
The [four root proofs](inputs/Utf8Helpers103.lean) and
[proof support](inputs/Utf8Helpers103Support.lean) preserve those exact statements.
The [source-bound driver](inputs/utf8_helpers103.py) binds subsequent runs to the
original RED plan and recompiles all selected source modules.

## Performed checks

RED001 compiled all eight dependencies, including the typed specification, with
empty streams before rejecting exactly four `rfl` stubs at the frozen lines.
GREEN001 and GREEN002 remain closed failed proof-development attempts. The first
required conversion/index/rewrite corrections; the second had one missing
`Option` congruence. Their failures are not semantic counterexamples and have not
been reclassified as passing.

Proof001 freshly compiled all ten source modules and the exact-type/axiom audit.
All ten source compilations have empty output streams. Export validation and a
fresh default-kernel process accepted the four roots and their **6614 transitive
declarations**, with only `Classical.choice`, `Quot.sound` and `propext`.
An actual single-root exported-proof mutation was rejected with a type mismatch.
Not every constant in every imported library was independently rechecked.

The outer job closed exit0 with unchanged source, no resource stop or storage
violation, empty tree/group and no killed leftovers. It used the existing
profile011 physical/per-run limits and phase76's original cumulative clock.

Both independent reviewers inspected actual sources, the complete exports and
single-proof mutation, all3236 bound import payloads, and closed execution
records. Neither reran Lean. One optional compiler-wrapper rehash was refused by
the existing symlink guard; it was not bypassed or counted as performed. The
qualified reused replay source/C/binary identities were checked. Complete
independent release reproduction remains open.

Result SHA256:
`ae6ce2f2b6f43e6803aa908cfde4940f315c47a9fc0432434cd9532ee27251f5`.

Support source SHA256:
`ddae8b6ba6688f77d99efbc18160675e4a3169fff7f8a6a89d8f66e8f64c434f`.

See the [machine-readable assessment](evidence/utf8-helpers103-assessment001.json)
for source, execution, export and review bindings.

## Remaining production obligations

These are universal results for actual generated helper bodies composed with
explicit read models. Concrete Rust caller/representation, live readable UTF-8
span and borrow/library adequacy remain open. The original higher-level native
string operations and their consumers still require that concrete composition.
This is not a complete native-source theorem, successful full admission
translation, whole P1-P8/Safety proof or product integration.

Complete language/actions, authority/Session, exact observations and identities,
durability/recovery/deployment, lifecycle performance and an independently
reproduced release remain required. Native954/quality022 and the retained079
256-object/history8 measurement remain unchanged: p50=164.937ms /p95=197.334ms
against50/100ms targets. This increment supplies no new speed result.

The published increment contains reviewable sources, expectations and scoped
assessment. Complete private source/tool/execution/export packets remain local;
this is not the complete independently reproducible production release.
