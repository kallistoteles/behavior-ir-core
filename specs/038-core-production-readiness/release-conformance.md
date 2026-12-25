# Public conformance of the frozen Core release

The CLI built from `42003d56d72d38ef83177634b52a956372626cd4` matched the
published v0.16.0 CLI in **433 cases**. The baseline uses the official Linux
release binary at commit `63a8c164523275e06ac1d7dc5330db4a899c9d99`.
The two executables have separately verified checksums.
[Published v0.16.0 baseline](https://github.com/kallistoteles/behavior-ir-core/releases/tag/v0.16.0)

The comparison checked exit status, complete stdout and stderr, any emitted
read record, and complete replay results. It froze 507 input files from the
candidate. The cases include all 106 immutable compatibility archive entries,
the fresh invocation fixture directory and its historical replay records, valid
and invalid wire modules, read and intent inputs, migration admission, command receipts,
and 30 verifier runs. An offline verifier rechecks the retained bytes and
rejects three controls covering a changed reply, changed exit, and missing
diagnostic stream.

Both binaries also passed the repository's existing invocation and
resulting-state expectation checks. The independent binding corpus reproduced all
ten full expected records from each binary. The original CLI comparison exposed
two mistakes in its checker. Version identifiers and schema hashes are plain
text, and the migration error goldens require diagnostic codes. The corrected
run checks those formats and preserves the full diagnostic bytes in both arms.

## Exact source inventory

The refreshed inventory binds **71 Rust files, 19 schemas and 15 semantic
and interface families** to release tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010`. It includes both invocation
owners. All 70 source paths from the optimized Core, Store and Verify compiler
receipts match the inventory. The optional validation-work module is the
remaining catalog entry. [Frozen release source inventory](https://github.com/kallistoteles/behavior-ir-core/blob/1121b7768819dcf3404da2bc8d071b3168eeefb8/specs/038-core-production-readiness/coverage-release-candidate.json.gz)

The comparison establishes compatibility for the frozen fixture cases.
Complete per-construct behavior and Safety comparisons, and whole-source
correspondence for the release, remain open. [Task ledger and acceptance criteria](tasks.md)

Verify the archived evidence with the [offline checker](evidence/release-conformance/verify_evidence.py)
and the release source inventory.

```sh
python3 -B verify_evidence.py release-conformance-evidence.tar.xz coverage-release-candidate.json.gz
```

[Evidence archive](evidence/release-conformance/release-conformance-evidence.tar.xz) · [Results and checksums](evidence/release-conformance/release-conformance-evidence.json)

## Exact wire dispatch and admission stage order

The frozen Core compiler output contains five exact byte matches for
fresh module versions. They select Exact, Lifecycle, Queries, Reads
and Commands in wire-version order from 0.4 through 0.8. The verifier
projects each compiled literal and discriminant case, including the
length check, both compare operands and both branch destinations.
The generated Lean data is compared with an independently specified
five-version decoder for every byte list. The compiled feature flags
are also compared with their declared profile rules.

Module decoding checks its dispatch header before it selects a
body decoder. The Commands route reparses under strict JSON, checks
wire lengths and calls the command body decoder. The four earlier
profiles use their respective legacy body routes. JSON admission
and builder completion call the same semantic admission routine.
Its success requires the profile check, absence of declaration
errors, a completed dependency order, and a built module with no
diagnostics. Failure at a stage prevents advancement to the next.

Nineteen existing tests passed from the locked Nix build. They include
all five accepted versions, unsupported headers, exact diagnostics,
duplicate version keys, command payloads, and builder parity. Ten Lean
statements passed fresh kernel replay. Seven changed compiler checks
were rejected. A separate compilation changed the Rust command version
from 0.8 to 0.9. Its actual projected table then failed the unchanged
Lean contract.

The projection covers eight frozen compiler bodies. The version and
feature checks use UTF-8 bytes and the ordinary semantics of the
compiler's string and discriminant operations. The routing evidence
uses existing JSON, declaration, dependency, typing and diagnostic
functions as stage boundaries. Their complete semantics and the
native representation of the normalized module remain open under P1.

[Reproduction archive](evidence/release-admission-dispatch/admission-dispatch.tar.xz) ·
[Manifest](evidence/release-admission-dispatch/admission-dispatch.json) ·
[Verifier](evidence/release-admission-dispatch/verify-admission-dispatch.py)

## Module admission on the corrected release package

The corrected resident host build and Linux musl release build
agreed on 143 module cases across wire versions 0.4–0.8. Both
admitted 66, refused 54 at semantic admission, and refused
23 during decode. Within each build the text and decoded routes
agreed on the complete typed representation for accepted modules.
The two builds matched the complete canonical report, schema,
semantic profile and canonical module wire. Re-admitting the
canonical wire reproduced those same projections.

The 10 valid fixture schema identities, 40 behavior and item
identity vectors and 61 ordered-error fixtures matched the
original expected values. The corrected CLI reproduced the exact
stdout, stderr and exit status in all 572 calls to the four public
admission and identity commands.

The complete release compiler bodies bind the public report and
module-report adapters. One fresh Lean statement checks unchanged
refusal forwarding and the admitted-module report projection
given the supplied admission and report-constructor semantics.
The checker rejected seven changed routes and observations.
Complete P1 decoding, typed representation and request
correspondence remain open. [Reproduction archive](evidence/release-corrected-module-admission/module-admission.tar.xz) · [Manifest](evidence/release-corrected-module-admission/manifest.json)

## Public Session lifecycle across wire versions

The frozen candidate admitted modules through the public Rust facade and
ran each fixture on the real Linux Journal adapter. An ordinary in-memory
Store reference produced the same complete invocation bytes, diagnostics,
accepted events and history references. Independently specified entity
values checked the post-state for each operation.

| Wire version | Additional operation exercised | Committed events | Recovered results |
| --- | --- | ---: | ---: |
| 0.4 | Local update, unchanged-content update | 2 | 3 |
| 0.5 | Entity creation | 3 | 4 |
| 0.6 | Query count stored by an action | 4 | 5 |
| 0.7 | Declared read with a count result | 4 | 6 |
| 0.8 | Command-only event retaining two identical intents | 5 | 7 |

All five versions exercised a missing-binding refusal. A sink rejected the
final flush on each of the 25 original operations. Core reported the failure
and then delivered the byte-identical result to a fresh sink. A fresh process
per wire version reestablished the expected history, recovered every original
response, and preserved all 53 Journal, recovery-support and lock files.
The tests retained both command occurrences with distinct occurrence identities
across recovery. The unchanged-content updates advanced history identity while
retaining state identity.

Each restart refused an older expected head. All 13 previously accepted
operations whose histories had since advanced could be delivered from their
original receipts. Those Sessions remained quarantined after delivery.

These are native comparisons for the named operations. Whole-release
correspondence, additional action/read/migration cases under the applicable
evidence policies, and production storage qualification remain open.
[Release criteria](release-candidate.md#production-release-criteria-still-open)

```sh
python3 -B verify-public-profiles.py public-profiles-evidence.tar.xz public-profiles-evidence.json
```

[Verifier](evidence/release-public-profiles/verify-public-profiles.py) · [Evidence archive](evidence/release-public-profiles/public-profiles-evidence.tar.xz) · [Evidence index](evidence/release-public-profiles/public-profiles-evidence.json)

## Action ordering and first failure

The frozen Core evaluator was checked across incoming constraints and invariants,
preconditions, effects, command guards and payloads, and resulting-state checks.
The compiled checks bind effect and command evaluation to the original state,
postconditions to the resulting state, and final command, change, and lifecycle
output to the successful command-bag branch after the resulting-state guard.
The checker inspected 785 reachable normal-return compiler blocks and rejected
11 altered routes, including changes to the state phase and bypasses of
first-failure and output guards.

The ordinary evaluator and prepared evaluator agreed on complete records,
diagnostics and observed fields and facts in all seven fixtures.

| Fixture | Observed result |
| --- | --- |
| Swap two fields | The fields became 9 and 4 from an original 4 and 9. The command payload retained the original value 4. |
| Failed precondition with a later overflowing effect | The precondition was the first failure. |
| Intermediate Int overflow | The addition of 1 to the maximum signed 64-bit integer produced the numeric overflow, before subtraction or the later effect could run. |
| Command payload error and a false postcondition | The payload error was the first failure. |
| False postcondition and failed child constraint | The postcondition was the first failure. |
| Child constraint and global invariant both fail | The child constraint was the first failure. |
| Global invariant fails after creation | The resulting-state global invariant was the first failure. |

The six failed fixtures returned empty change, lifecycle and command products.
The existing action-order and command suites passed all 17 native tests.
These checks use the frozen current 0.8 evaluator and preserve its named
expression, binding, rule and record-encoding obligations. Full P2 remains
open. [Production release acceptance](release-acceptance.md)

    python3 -B verify-action-order.py action-order-evidence.tar.xz action-order-evidence.json

[Verifier](evidence/release-action-order/verify-action-order.py) · [Evidence archive](evidence/release-action-order/action-order-evidence.tar.xz) · [Evidence index](evidence/release-action-order/action-order-evidence.json)

## Checked integer evaluation and ordered sums

The frozen compiler output binds integer addition, subtraction and
multiplication to the corresponding signed 64-bit checked operations.
The left child is evaluated first. A failed child returns its original
error before the enclosing arithmetic checks its operand types or
computes its result. The success arm reads the checked value, and the
overflow arm reports numeric overflow for the original expression.

The integer sum starts at zero and consumes the supplied member order.
It evaluates each member and checks each intermediate addition before
continuing. A later member cannot repair an overflow in an earlier
prefix. The native projection checks the zero initialization, loop
advance, value and error returns, and the exact operand order in the
extracted evaluator and sum routes.

A fresh Lean kernel checked eleven statements. They compare the
compiler-projected operation selector to an independent arithmetic
specification and prove exact bounded results, first-error precedence,
and the equivalence between a successful sum and bounded intermediate
prefixes. Seven changed compiler routes and two changed Lean models
were rejected. A separate compilation changed the Rust subtraction
arm to checked addition. Its actual projected selector failed the
unchanged Lean law.

The locked packaged CLI matched 550 public-read outcomes against a
separate unbounded integer oracle and the earlier release byte for
byte. That includes 379 values and 171 complete overflow records.
The cases cover plain integers, integer nominal addition, both operand
failures, empty and overflowing sums, and member-order permutations
with identical original output.

The laws use the compiler's ordinary signed checked-arithmetic
semantics. The sum law starts from the ordered members supplied to the
fold and uses the outcomes of their existing evaluation. Complete
query selection, recursive evaluator correspondence, other numeric
domains and complete P2 composition remain open.

[Reproduction archive](evidence/release-integer-evaluation/integer-evaluation.tar.xz) ·
[Manifest](evidence/release-integer-evaluation/integer-evaluation.json) ·
[Verifier](evidence/release-integer-evaluation/verify-integer-evaluation.py)

## Selective evaluation and observed reads

The frozen evaluator walks the children of Boolean expressions in
order. `and` stops on false and `or` stops on true. It returns an
earlier child error immediately. The corresponding `all` and `any`
folds apply their respective stop values to the supplied sequence of
members. Exhaustion returns true for `and` and `all`, and false for
`or` and `any`. A `value_or` default runs only after a successful
absent result. An existing value or an earlier argument error returns
directly.

The compiler projection checks the actual iteration steps, child and
predicate error returns, Boolean stop and exhaustion values, and the
optional default branch. The Lean model checks the compiled flags and
proves that a decisive child or member error excludes later reads.
A continuing branch preserves the reads that it performed. The option
laws preserve the earlier reads and add the default's reads only
when the original value is absent.

Ten statements passed fresh kernel replay, with seven changed compiler
routes and two changed Lean models refused. A separate compilation
changed the Rust present-value branch to evaluate the default. Its
actual compiler output showed default evaluation in both branches,
contradicting the frozen route.

All 76 public reads matched the complete earlier release bytes and
an independent oracle for results, errors and observed fields. The
corpus includes skipped overflowing operands and defaults, a present
zero, empty sets, first errors and early termination over reversed
input members. All eighteen forward and reversed query pairs retained
identical complete records.

The proofs relate these compiled control paths to ordered calls and
their observations. Complete typed child evaluation, query
materialization and observation composition remain open under P2 and
P6.

[Reproduction archive](evidence/release-selective-evaluation/selective-evaluation.tar.xz) ·
[Manifest](evidence/release-selective-evaluation/selective-evaluation.json) ·
[Verifier](evidence/release-selective-evaluation/verify-selective-evaluation.py)

## Independent transition comparison on the corrected package

The exact corrected Linux musl CLI matched the independent
`Core038.Transitions` evaluator on 60 typed action fixtures across
wire versions 0.4–0.8. The comparison covers status, resulting rows,
exact published changes, lifecycle products, command payload
multiplicity, 124 ordered trace steps and the diagnostic code and
location at the first refusal. The packaged CLI also replayed all
60 complete original records successfully.

The native subject probe supplies the admitted command emission
order and expression identities before evaluation. In two cases
admission orders emissions differently from the source list.
The independent evaluator consumes the admitted order and predicts
the complete selected execution trace. Command results are compared
as a bag with multiplicity. For all 21 arithmetic failures the
diagnostic projection checks the actual failing expression's
location. In ten of those cases the public reason locates the
enclosing check and the original node identifies the inner failure.

The 32 original independent model checks passed in Lean 4.30.0
after three proof-only compatibility adjustments. Three changed
native fixtures independently detect a changed write, a different
first overflow and an omitted duplicate command. The experiment
proves finite conformance for the recorded projection, with
normalized admission and the bound input as premises. Complete
P2 correspondence, independent admission and exact encoding of the
other original observations remain open.

[Reproduction archive](evidence/release-corrected-independent-transition/independent-transition.tar.xz) · [Manifest](evidence/release-corrected-independent-transition/manifest.json)

## Query predicates and resulting-state membership

The frozen evaluator evaluates the left query first and, if it
succeeds, evaluates the right query before combining the two
membership results. This preserves a right-side error even when
the left result alone determines the Boolean result of the set
operation. A `where` evaluates its base first and skips the
predicate on a nonmember. When the predicate runs, the evaluator
restores its saved candidate context before returning either its
value or error.

On the fresh membership route the compiled evaluator sorts and
deduplicates the identities before recording the query fact. The
resulting-state route uses the captures from the requested phase
for the parent query, discards parent membership for removed or
bound rows, and reevaluates remaining bound and created candidates.
The ordered view includes only reevaluated members and unaffected
parent members.

A fresh Lean kernel checked fourteen statements. The compiler-derived
truth table agrees with union, intersection and difference, including
the direction of subtraction. The model preserves the first error,
exact membership and the effect of replacing an individual row.
Seven changed compiler routes and two changed Lean models were
rejected. An isolated Rust change introduced an early success for
union. The mutated compiler output exposed a true-return path that
skipped the right query, which the frozen route excludes.

The packaged CLI matched 207 complete results against the earlier
release byte for byte and against independent outcomes. The corpus
includes ordered projections, empty queries, left and right errors,
edits, removals and creations. Each action count also has wrong-count
controls. A threshold-edit case exercises a resulting-state capture
that changes the parent query's membership. The published record
keeps the resulting-state threshold and its corresponding ordered
parent membership, and the postcondition counts the resulting
members.

The checks establish selected native routes and membership laws.
The model uses the existing ordered container operations and exact
candidate predicate results as premises. Complete data
representation, query dependency and whole-evaluator composition
remain open under P2 and P3.

[Reproduction archive](evidence/release-query-membership/query-membership.tar.xz) ·
[Manifest](evidence/release-query-membership/query-membership.json) ·
[Verifier](evidence/release-query-membership/verify-query-membership.py)

## Exact rational bounds and explicit rounding

Core checks each reduced rational component against a 511-bit
limit. A larger unreduced fraction can fit after cancellation.
Division by a zero right operand returns the division error before
rational division. Explicit rescale uses the requested grid and
rounding mode, then checks that the result fits the decimal
representation and the target nominal's fixed range.

The compiled selection was extracted from the frozen source.
A fresh Lean kernel checked twelve statements covering the selected
floor or ceiling, signed ties, exact grid points, the half-grid
error bound for nearest rounding, and both component limits.
A build of an isolated Rust change reversed the parity test for
half-even ties. The unchanged Lean specification rejected all four
altered tie selections. It also rejected changed projections that
moved exact grid points or raised the component limit to 512.

A runner linked to the optimized Core library from the locked Nix
release matched an independent fraction oracle in 1,987 cases.
The packaged CLI matched 306 complete public reads byte for byte
with the earlier release, including 36 exact division-by-zero and
fixed-range error records. The public cases cover all six modes at
three fixed scales and compare the reported value or first
diagnostic against independent expectations.

The compiler projection uses the library representations and
operations for reduced rationals, signed floor, parity and decimal
parsing as premises. The native corpus exercises selected exact
arithmetic and conversion boundaries. Whole-evaluator numeric
composition remains open under P2.

[Reproduction archive](evidence/release-exact-rounding/exact-rounding.tar.xz) ·
[Manifest](evidence/release-exact-rounding/exact-rounding.json) ·
[Verifier](evidence/release-exact-rounding/verify-exact-rounding.py)

## Standalone read decoding and admission

The compiled standalone document decoder accepts the exact wire 0.7
header. It decodes the JSON, opens the outer object, checks the
version, decodes the read body, and finishes the closed outer object
in that order. The public read request selects the transport codec
from the module's profile. An ad-hoc selector must have one member
named `definition`. Its admission error returns through the public
request path before expression evaluation starts.

The standalone JSON and Builder routes use the same read typechecker
with the ad-hoc flag. Each route supplies the admitted module's enum,
nominal and entity declarations, read names and derived definitions,
with an empty command declaration map. The Builder retains those
declarations and normalizes locations in its copied input. Both
routes return the typechecker's complete diagnostics and return
a typed read only after it supplies a candidate without errors.

A fresh Lean kernel checked thirteen statements about the extracted
decisions and the generic stage relations. They include version
equality, profile dispatch, first-error precedence, the exact named
selector, and equivalent JSON and Builder admission on the same
decoded and normalized subject. An isolated Rust compilation changed
the standalone version to 0.8. The projected version then failed the
unchanged expected statement. Six altered compiler routes, three
other changed projections and a substituted proof also failed.

All 30 native tests in the five read suites passed on the locked Nix
build. The separate timing campaign covers complete ad-hoc outcomes
and admission reports across all five enclosing module profiles.
[Standalone read measurements](release-deployment-lifecycle.md#standalone-read-admission-costs)

The proof composes the checked routes under the named JSON, map,
source-location normalization and typechecker relations. It covers
the selected native admission boundary. Representation and
typechecking for every read body and complete read execution
remain open under P1 and P2.

[Reproduction archive](evidence/release-standalone-read/standalone-read.tar.xz) ·
[Manifest](evidence/release-standalone-read/standalone-read.json) ·
[Verifier](evidence/release-standalone-read/verify-standalone-read.py)

## Read projection order and failed rows

The selected compiler routes sort query members by string identity before
walking the result. They walk projected items in the admitted sequence,
encode successful items, and append a completed object only after the
item loop finishes. A failed item restores the previous candidate and
returns through the error path. The empty and successful query paths
restore that candidate and return one array. A bound projection returns
one object. Both successful paths insert the identity under `id`.

The read evaluator passes the complete projected value to the result
record or passes a single evaluation reason. Both branches reach derived
and observed record assembly. The record tests cover LegacySync and
CommandIntents conventions, including the first member and item in
LegacySync diagnostics and the corresponding overflow operands in
CommandIntents reason details.

The locked release candidate and the earlier published CLI returned
the same exit status and byte-identical complete record in all 252
public cases. Independent expectations checked 176 values and 76
evaluation errors, including sorted and empty queries, filtering, item
order and a failed row after an earlier completed row.

A fresh Lean kernel checked eleven statements about the extracted keys
and abstract row and item traversal. The compiled check also rejected
five changed branches or operations. An isolated Rust recompilation
changed the query identity key to `member`. The extracted key then
failed the original Lean statement, while the bound identity key stayed
`id`.

The check covers the selected normal compiler routes and the stated
row and item model. It uses admitted queries, member ordering,
expression results, encoding and map behavior at those boundaries.
Whole-language execution and public observation correspondence
remain open under P2 and P6.

[Reproduction archive](evidence/release-read-projection/read-projection.tar.xz) ·
[Manifest](evidence/release-read-projection/read-projection.json) ·
[Verifier](evidence/release-read-projection/verify-read-projection.py)

## Reference query folds

The frozen compiler routes distinguish the six fold operators.
`any` stops after true, `all` stops after false, and reference
`unique` stops after a duplicate encoded key. Each empty scan
returns its operator's identity. `min` and `max` retain the
first value at a tie and return absence for empty membership.

The checked integer path starts at zero and performs one checked
addition per visited item. It exits on the first overflow even
when later terms would bring the final mathematical sum back in
range. The exact path checks addition at each item. A fixed-scale
total also checks its grid and range on each intermediate sum and
again at the end. The matching admitted plain-decimal read cases
keep the exact total and the rational cases preserve the reduced
value up to the exact bound.

The frozen candidate and the earlier release agreed byte for byte
on 318 complete public records across the two read profiles,
including 258 values and 60 evaluation errors. An independent
ordered calculation checked the returned value or first error,
every member reported by the query, and every field value
actually read before completion or failure. The cases include
empty membership, duplicate short-circuit, signed integer and
integer-nominal overflow, fixed-scale cancellation after overflow,
and rational prefix overflow before subsequent cancellation.

A fresh Lean kernel checked eighteen statements about the compiler
projections and abstract scan. An isolated Rust recompilation
changed checked integer addition to subtraction and failed the
same arithmetic statement. Five changed compiler routes and a
substituted proof were also rejected.

The check assumes the membership input and child evaluation
relations at the fold boundary. The abstract scan uses explicit
read events and the checked integer model. The exact rational and
fixed-scale library results are separately observed in the public
corpus and bound to the named calls in the compiler check.
Optimized delta uniqueness and whole-language correspondence remain
open under P2 and P3.

[Reproduction archive](evidence/release-query-fold/query-fold.tar.xz) ·
[Manifest](evidence/release-query-fold/query-fold.json) ·
[Verifier](evidence/release-query-fold/verify-query-fold.py)

## Archived CommandIntents uniqueness replay

The released v0.12.0 evaluator recorded one query per affected key when
checking an inherited uniqueness invariant. In a historical CommandIntents
decision the captured evidence also includes the complete parent universe.
The previous Core038 candidate rejected 20 of 150 genuine v0.12.0 records.
It fed those internal query observations to the input validator, which
only recognizes query definitions declared in the module.

The correction reconstructs historical standalone query observations from
the validated parent universe. Replay compares the complete recreated
decision with the original, including every query and its result. An
archived input refusal retains its original submitted facts. The
provider-backed path continues to establish observations from its historical
provider and compare the complete result.

The corrected Linux release CLI reproduced all 150 original records and
returned byte-identical fresh decisions against the previous candidate
in all 150 cases. The provider-backed public
invocation route replayed 150 original invocation envelopes, and all 150
fresh invocation envelopes matched the previous candidate byte for byte.
The corrected package also matches all 433 cases in the previous public
conformance campaign, including 122 follow-up replays. The rebound source
inventory identifies one changed implementation file and the same 19
schema documents.

The uniqueness matrix includes entering and leaving filtered membership,
simultaneous updates, creation, removal, replacement, and
uniqueness nested under conjunction, negation and disjunction. An added
regression test covers genuine allowed, denied and invalid archived
records, a changed query result, and an omitted query.

The compiled replay guard removes only the query section from the cloned
request facts for a historical CommandIntents decision. The compiled
return checks the original decision against the complete recreated value.
A fresh Lean kernel checked eleven scoped statements about these decisions
and the abstract exact comparison. The compiler route checks reject three
changed routes, and the Lean checks reject three changed projection inputs
and a substituted theorem proof.

Re-extraction on the corrected tree matches nine prior scoped compiler
groups byte for byte. Among the seven selected Core action-replay bodies,
the correction changes `reproduce_decoded_record_for`. The updated guard
and return checks above cover that function's changed boundary.
The corrected endpoint's Store compiler output matches fourteen prior
groups, including Journal publication, recovery support and archived
action replay. Those groups use the same checked-overflow release
profile. The comparison retains the four differences seen when compiling
Store with the default Cargo release profile.

The correction is commit `5d4e3c5a577e9419ea7337163afbbe7a9889e3ef` on
the previous candidate. All 13 canonical gates and all five release checks
passed for its tree. The first run reached determinism and stopped because
the launcher had placed the built CLI outside the path expected by the
script. The remaining gates ran after the target directory was restored
to the expected path. The archive retains both runs along with the source
patch, original records and exact comparisons.

The corrected endpoint completed the frozen ext4 guest campaign. Its five p95 measurements were 23.973, 70.135, 23.173, 62.928, 58.630 ms. 4 of 5 met the 65 ms limit. The offline review matched 3,721 original products, including all eight observations for 682 operations, and checked 22 process restarts. Recovery matched the previous results for 280 archived interruption images and 10 negative controls.

The controlled guest and archived images establish scoped recovery evidence.
Physical interruption qualification on the intended device, complete source
correspondence for P1–P8 and independent release acceptance remain open.
The qualification kit uses the corrected endpoint and preserves the
original workload and expected products byte for byte.

[Qualification kit](evidence/release-archived-uniqueness/qualification-kit.tar.xz) ·
[Kit manifest](evidence/release-archived-uniqueness/kit-manifest.json) ·
[Host result verifier](evidence/release-archived-uniqueness/verify_host_run.py)

[Exact source checkout](evidence/release-archived-uniqueness/archived-uniqueness-source.tar.gz) ·
[Source patch](evidence/release-archived-uniqueness/archived-uniqueness.patch) ·
[Reproduction archive](evidence/release-archived-uniqueness/archived-uniqueness.tar.xz) ·
[Manifest](evidence/release-archived-uniqueness/archived-uniqueness.json) ·
[Verifier](evidence/release-archived-uniqueness/verify-archived-uniqueness.py) ·
[v0.12.0 release](https://github.com/kallistoteles/behavior-ir-core/releases/tag/v0.12.0)

### Archived binding refusals and missing parent facts

A standalone v0.7 decision from the published v0.12.0 evaluator can refuse two
state bindings to the same entity and omit the parent universe. The original
CLI and both 038 candidates refused standalone replay of that decision because
the recorded input lacked the complete parent. The refusal predates the
uniqueness correction.

The corrected native Core reproduced the exact archived decision bytes with
the complete original parent supplied through the historical fact provider.
It refused both a missing parent and a changed parent. The public invocation
envelope from the same historical release carries the original binding
refusal and replays successfully. The current v0.8 standalone decision retains
the complete parent and replays successfully using that evidence.

Do not treat an omitted parent as an empty world or infer a historical parent
from the two recorded bindings. Exact reproduction of this standalone decision
requires the original parent from an independent source. Preserve invocation
envelopes when the original caller used the invocation interface.

[Original files, native probe and results](evidence/release-archived-uniqueness/archived-binding-boundary.tar.gz)

## Equality of complete recorded results

On source `5d4e3c5a577e9419ea7337163afbbe7a9889e3ef`, the compiled decision and
read comparator returns a match only when its recursive difference check
returns no mismatch, or when the complete equality shortcut succeeds. The native
route check binds both inputs at the public entry, array traversal up to the
longer length, both objects' key sets, missing-child handling, and propagation
of a recursive mismatch. The same four compiler bodies were extracted byte
for byte under the default and checked-overflow resident release profiles.

The Lean model proves that the difference walk returns no mismatch exactly
when the two finite trees agree on their scalar values, every array index and
every object key. It also proves that the first returned mismatch in a scan
has no preceding mismatch. The fresh kernel checked ten roots. The bridge
uses the native collection traversal, complete key enumeration, lookup,
scalar comparison and equality shortcut contracts. Library refinement,
rendered text for arbitrary values and whole P6/P7 remain open.

The optimized native probe matched an independent diagnostic oracle across
1,521 complete comparisons, including 1,480 unequal pairs with exact
diagnostic text. The generated-code checks rejected six changed routes.
The theorem checks rejected two changed walks and a substituted proof.

[Evidence archive](evidence/release-observation-comparison/comparison-evidence.tar.xz) · [Artifact manifest](evidence/release-observation-comparison/comparison-evidence.json)

### The native equality shortcut

The optimized Core library calls the same `serde_json::Value` equality
specialization from public comparison and archived decision replay. Both calls
receive the original and the reproduced value. A false result enters the
recursive difference walk with those same arguments.

The extracted shortcut dispatches on equal JSON variants. Arrays compare
their lengths and then compare corresponding elements through the final index.
Objects compare their lengths and then compare corresponding key lengths,
key bytes and values. The object check relies on valid map storage and the two
iterators enumerating every entry in key order. Valid array storage, scalar
representation, byte comparison and formatting retain their stated contracts.

A fresh Lean kernel checked nine roots, including exact refinement of the array
countdown and of the length check followed by a paired object scan. The model
connects that shortcut to complete recursive equality. Seven altered native
routes, three altered models and a substituted proof were rejected. The
optimized probe matched the independent equality and diagnostic oracle on
1,581 pairs, including 60 additional cases with multi-node maps, long arrays
or long strings. Full P6/P7 correspondence and P1–P8 acceptance still require
the other relations in the release contract.

[Equality evidence archive](evidence/release-observation-comparison/equality-shortcut.tar.xz) · [Artifact manifest](evidence/release-observation-comparison/equality-shortcut.json)

### Forward object iteration

The B-tree iterator now has a refinement for complete forward traversal on a
valid immutable representation. The Lean model proves that the next step
returns the first remaining entry, moves the cursor to the exact remaining
sequence, and decreases the count by one. It covers the first leaf,
ascent past finished subtrees, and descent to the right child after an
internal separator. Starting at the root yields the full ordered sequence,
and key iteration projects the key from the same entry.

The evidence checks both cursor arms in the actual optimized Core equality
function and eight selected bodies from a same-type standard-library adapter.
The adapter and native probe rebuilt byte for byte. Fifteen roots passed a
fresh Lean kernel replay. The checks rejected seven changed native routes,
three changed models, and one substituted proof. The native probe matched
20,852 ordered key/value entries, as many key-only results, and remaining
counts across 60 maps of up to 4,097 entries.

The model assumes initialized, correctly linked tree storage, exact heights
and lengths, ordered unique keys, and an immutable borrow. Proving those
representation invariants across all mutations and completing P6/P7 remain
separate release obligations.

[Forward iterator evidence](evidence/release-observation-comparison/forward-iterator.tar.xz) · [Artifact manifest](evidence/release-observation-comparison/forward-iterator.json)

### Equality of numeric leaves

With the locked serde_json feature set, nonnegative integers, negative
integers and finite binary64 values are separate variants. Integer
comparisons use the exact 64-bit payload. Floating comparisons use ordered
equality, so the two signs of zero compare equal. The numeric equality key
used in the Lean model preserves this distinction between variant and
value. Its binary64 proof decodes fields, orders exact magnitudes by
exponent, and shows that equal magnitudes have equal exponent and fraction.

The rebuilt recursive model uses the typed numeric equality key in place
of an abstract string token. Four optimized Core equality bodies, the
public and replay entry points, and the diagnostic walk's scalar fallback
bind the proof to the release comparator under its storage and instruction
semantics. Fourteen roots passed a fresh kernel. The native probe matched
5,529 cases, including 676 pairs in which the public constructor rejected
a non-finite value. Six changed native routes, three changed models and a
substituted proof were rejected.

These checks cover numeric comparison and its composition with the
difference walk. Decimal formatting, arbitrary diagnostic output and
complete P6/P7 remain separate obligations.

[Numeric equality evidence](evidence/release-observation-comparison/numeric-equality.tar.xz) · [Artifact manifest](evidence/release-observation-comparison/numeric-equality.json)

### Ordered diagnostic paths

The diagnostic walk orders the union of both objects' keys by their UTF-8
bytes. On sorted input, removing adjacent duplicates produces the same
strictly ordered keys as the independent comparison model. The first
object key where a difference is reported is the least such key in the
union. The direct text walk agrees with rendering the structural path
reported by that model, including ascending array indices, empty keys
and literal dots and brackets in a key.

The compiler checks bind the short and general sort entry points, adjacent
key comparisons, early return from the object walk, and the dot and
bracket format literals. The proof uses the sorting permutation contract
and assumes valid string storage and decimal index formatting. The
unmodified optimized probe matched 1,909 comparisons, including 1,877
complete differing diagnostics. Fifteen roots passed a fresh kernel.
Six changed compiler routes, three changed models and a substituted proof
were rejected. Rendering arbitrary leaf values and composing the full
P6/P7 relations remain open.

[Ordered diagnostic evidence](evidence/release-observation-comparison/ordered-diagnostic-paths.tar.xz) · [Artifact manifest](evidence/release-observation-comparison/ordered-diagnostic-paths.json)

### Compact rendering of diagnostic payloads

The mismatch model now retains each original payload at the selected
structural path. It distinguishes absence from a present JSON null and
preserves the original number representation for display. The proof
relates the byte-run escape scanner to independent per-byte escaping and
checks the 256 entries in the compiled table. It also proves compact
array and object streaming agrees with joining the given ordered entries.

The compiled routes bind the diagnostic's original operands and missing
marker to serde_json's compact writer, including the escape table, the
lowercase hex digits and the array and object delimiters. The native
probe matched compact display and the complete standalone and nested
messages in 1,189 cases, including 1,166 with a difference. Thirteen roots
passed a fresh Lean kernel check. The checks rejected six altered native
routes, three altered models and a substituted proof.

The proof assumes valid UTF-8, valid ordered map entries, successful
format-sink writes and the decimal number formatter's output. Complete
P6/P7 and production qualification remain open.

[Compact rendering evidence](evidence/release-observation-comparison/compact-json-display.tar.xz) · [Artifact manifest](evidence/release-observation-comparison/compact-json-display.json)

### Decimal numbers in diagnostic payloads

The compact writer's integer routes are linked to itoa, and the finite
binary64 route is linked to zmij. The integer proof checks grouping into
decimal pairs, the first compiled reciprocal quotient, the 20-digit
unsigned extent, and the signed magnitude including the minimum i64.
The 100 decimal pairs come from the linked executable. The verified
integer arithmetic now supplies the numeric printer of the earlier
diagnostic model for those variants.

The native probe matched an independent exact-rational oracle in all
39,712 cases. The cases include 14,484 integers, 25,210 finite binary64
values and 18 rejected nonfinite patterns. The oracle checks the shortest
decimal selected from the exact rounding interval and applies the locked
notation rules. The probe compares both standalone and compound output in
Core's actual diagnostic path. Seventeen statements passed a fresh Lean
kernel. Five altered native routes, three altered models and a substituted
proof were rejected.

The floating-digit selection algorithm has bounded empirical coverage.
Its general source and machine refinement still remain open, as do the
whole P6/P7 relations and deployment qualification.

[Decimal rendering evidence](evidence/release-observation-comparison/decimal-rendering.tar.xz) · [Artifact manifest](evidence/release-observation-comparison/decimal-rendering.json)

### Binary64 scaling in diagnostic payloads

The locked optimized writer's three tables were extracted from the linked
probe and checked against exact arithmetic. All 618 normalized powers,
2,048 shift entries and 633 tagged exponent spellings matched. All 4,093
applicable finite exponent and boundary-mode combinations satisfy the
scale inequalities and use shifts from 3 to 7.

Six statements passed fresh Lean kernel replay. They cover the carry,
exact high product, the cached multiplier's one-unit error bound, the
pre-multiplication shift bound and both finite exponent ranges. The
checks reject alterations to each table, a removed carry and a substituted
proof. The remaining P6 work includes the rounding and shortest-digit
selection correspondence and composition through the full observation.

[Binary64 scaling evidence](evidence/release-observation-comparison/binary64-scale.tar.xz) · [Artifact manifest](evidence/release-observation-comparison/binary64-scale.json)

### Binary64 rounding in diagnostic payloads

An exact integer certificate compares the fixed-point model of the locked
writer against the rational rounding intervals for every nonzero finite
binary64 magnitude. Across 49,128 affine comparisons it checks the
admitted integers and the ten terminal-digit thresholds for the regular
exponent and parity cases. Two decompositions of the exact sums agree on
every aggregate. Direct exact arithmetic and the independent shortest
decimal oracle cover all 2,046 boundary-mode powers of two.

Nine supporting statements pass a fresh Lean kernel, including the
pointwise inference from ordered equal sums and the carry and borrow
reductions. The check rejects a changed compiled bias, three changed
rounding decisions and a substituted proof. The artifact records a concrete
input for each altered rounding decision. Instruction landmarks connect
the verified model to the original binary. Full machine correspondence
and the exact digit packing, layout and output composition remain open
under P6.

[Binary64 rounding evidence](evidence/release-observation-comparison/binary64-rounding.tar.xz) · [Artifact manifest](evidence/release-observation-comparison/binary64-rounding.json)

### Binary64 digit packing and layout in diagnostic payloads

The audit executed the frozen probe's 148-byte scalar and SSE2
arithmetic block byte for byte with the linked constant vectors.
Every four-digit word value passed in each of the four positions. A
buffer model checked all 41,778 digit-length, exponent and sign layouts
with distinct markers, including both fixed and scientific notation.
Across 25,210 finite values and 18 nonfinite refusals the whole native
diagnostic path matched the earlier original observations. The byte layout
model matched the number text in that corpus.

Twelve statements passed a fresh Lean kernel, including exact reciprocal
division, two-digit packing, the subnormal quotient and remainder, and
the 24-byte buffer bounds. A changed vector, changed punctuation and
substituted proof were rejected. Complete machine correspondence for the
surrounding writer and the whole observation and delivery composition
remain open under P6.

[Binary64 layout evidence](evidence/release-observation-comparison/binary64-layout.tar.xz) · [Artifact manifest](evidence/release-observation-comparison/binary64-layout.json)

### Complete replay comparison response

The diagnostic model now composes the typed equality shortcut and ordered
first difference with both original payloads, compact streaming, and
the outer replay response's string escaping and field omission. Its
comparison and rendering bounds follow from the complete input trees.
Thirteen statements pass a fresh Lean kernel, including invariance for
adequately covered depths.

A new probe links the earlier optimized Core libraries and matched all
26,145 complete response comparisons. This includes 25,210 previously
checked binary64 values embedded in compound diagnostics, signed zeros,
control characters, UTF-8 keys, and payloads up to 513 levels deep.
The explicit response serializer, the derived field order and the
original error text matched independently checked output. Three
separately built controls and a substituted proof were rejected.

The check covers the comparison and response boundary. It retains a
named premise for the native float writer and leaves full adapter
composition, physical delivery and P7 replay open.

[Replay response evidence](evidence/release-observation-comparison/replay-response.tar.xz) · [Artifact manifest](evidence/release-observation-comparison/replay-response.json)

### Invocation replay and delivery on the release CLI

The exact packaged musl CLI matched 544 complete invocation replay
responses from 52 immutable records. The checks include exact stdout,
process exit code and diagnostic files for both matches and directed
refusals. Invalid decimal and duplicate-key inputs check the different
strict CommandIntents and Legacy transport responses.

Ten traced delivery cases check diagnostic write, file sync, rename,
parent sync and undeliverable stdout across both semantic outcomes.
Before rename, the previous diagnostic survives. After rename, the new
diagnostic is visible even if parent sync reports an error. When stdout
fails after diagnostic publication, the CLI returns operational status
3 and the diagnostic remains available. Each retry reproduces the
original stdout and diagnostic bytes.

Eleven supporting statements passed a fresh Lean kernel, including
header order, transport rejection, preservation of a diagnostic across
stdout failure and exact healthy retry. The intended production storage
interruption campaign and whole source correspondence remain open.

[CLI replay delivery evidence](evidence/release-observation-comparison/cli-replay-delivery.tar.xz) · [Artifact manifest](evidence/release-observation-comparison/cli-replay-delivery.json)

## Exact retained invocation observations on the selected source

The current action replay path may retain the original rendered invocation
bytes after reconstructing the observation. It compares the full ordered
frame, including the two identity fields, before using that text. If
the frame differs, it removes the temporary outer identity and continues
through ordinary rendering. The prepared action recovery check also
requires the reproduced observation and independently reconstructed
diagnostics to match the original.

On the selected source, 25 compiled route claims and seven model
statements passed a fresh Lean kernel check. The model establishes exact
ordered equality for adequately bounded strict JSON values and connects
equal reconstructed values to the original rendering. The verifier
rejected a changed fallback field in the compiler excerpt and an invalid
array-order equality. Eight native invocation tests passed. The probe
linked the optimized release libraries and matched both complete
renderings and the equality result for 783 independent strict JSON
pairs, including repeated elements and nesting to 60 levels.

The byte reuse proof retains the original rendering and exact native
representation premises. Complete P6 observation construction and P7
replay correspondence remain open.

[Compiler excerpts, comparison cases and verifier](evidence/release-invocation-observations/invocation-observations.tar.xz) · [Artifact manifest](evidence/release-invocation-observations/manifest.json)

## Compiler-wide impact of the archived replay correction

The two candidate trees were built with Rust 1.98.1, the same locked
dependency versions and the optimized x86-64 Linux profile used by the
qualification endpoint. The audit compares the complete default-feature
library compiler output for all five workspace packages. One implementation
file changed in the source tree. The other changes were the regression
test and its four fixtures.

| Package | Earlier entries | Current entries | Byte-identical entries | Entries with only printing differences | Unmatched earlier | Unmatched current |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `behavior-core` | 3,620 | 3,622 | 2,464 | 1,155 | 1 | 3 |
| `behavior-store` | 2,425 | 2,425 | 2,425 | 0 | 0 | 0 |
| `behavior-verify` | 2,285 | 2,285 | 2,285 | 0 | 0 | 0 |
| `behavior-engine` | 5 | 5 | 5 | 0 | 0 | 0 |
| `behavior-cli` | 495 | 495 | 495 | 0 | 0 | 0 |

Store, Verify, Engine and the CLI library emit byte-identical complete
captures. In Core the remaining change is
`reproduce_decoded_record_for` and two new constants owned by that
function. The audit retains the named call sites that lead to the changed
record reconstruction. Those callers can return different replay
results through the changed callee even though their local compiled
bodies agree.

The comparison keeps literal bytes, allocation payloads and references.
It removes unreferenced allocation display numbers and relocates compiler
closure and impl coordinates only along unchanged lines of the modified
source file. Its controls accept display-only changes and reject seven
changes to a fixture, including an added declaration, changed literal
bytes and an altered referenced allocation. These are compiler output
comparisons for the GNU release qualification profile. The separate
static release build and exact public behavior checks retain their own
evidence. Complete P1–P8 correspondence and production acceptance remain
open.

The archive contains both complete compiler captures, stored by content
so identical outputs appear once. After unpacking, run
`python3 -B materialize.py capture` and then
`python3 -B verify.py capture`.

[Reproduction archive](evidence/release-compiler-impact/release-compiler-impact.tar.gz) · [Artifact manifest](evidence/release-compiler-impact/release-compiler-impact.json)

## Language correspondence on the corrected candidate

A fresh comparison bound 74 of 75 native compiler excerpts across
eleven language and reuse packages to the frozen release candidate.
After removing only Rust source coordinates, the scoped bodies agree
with the prior evidence for wire admission, action and child check
ordering, checked arithmetic, selective evaluation, query
membership, exact rounding, read admission and projection, and
ordered folds. The registry identifies each compilation profile. The
decimal conversion body matches the earlier evidence using the
default release profile in the locked Nix developer shell.

The one different excerpt is the intentional archived record
reproducer correction. The current native body still routes an
eligible prepared match through the checked result and uses the
ordinary or prepared evaluation paths on their corresponding
misses. Every successful return still passes the complete original
record comparison. The retained-fallback proof includes an older
version of that body, so the current gate has its own check and the
one previous excerpt stays marked different.
[Corrected archive replay checks](release-prefix-replay.md#replay-compiler-evidence-on-the-corrected-candidate)

Eight archived proof packages reran successfully, with 99 statements
checked in fresh Lean kernels. Three other packages reran their
compiler-route checkers and rejected 31 retained controls. These
results connect the selected bodies and their named obligations to
the corrected source. Whole-language representation, recursive
semantics and the remaining verified-reuse correspondence stay open.
[Reproduction archive](evidence/release-frozen-language-correspondence/frozen-language-correspondence.tar.xz) · [Artifact manifest](evidence/release-frozen-language-correspondence/frozen-language-correspondence.json)

## Language correspondence on the packaged preview

The v0.17.0 package capture accounts for all 75 entries from the earlier
eleven language and reuse proof packages. Seventy-two excerpts match byte
for byte and two differ only in compiler source coordinates. The remaining
record reproducer matches its corrected counterpart. The branch checker
confirms both prepared and ordinary evaluation paths reach the full
original-record comparison before returning success.

Fresh Lean kernels checked 99 statements. The native route checkers
rejected all 31 retained controls. The exact packaged CLI also reproduced
the complete original output and exit status in all 1,139 public cases.

| Corpus | Exact outcomes |
| --- | ---: |
| Checked integer arithmetic and sums | 550 |
| Exact rounding | 306 |
| Query membership | 207 |
| Selective evaluation and observations | 76 |

The compiled evidence covers the selected expressions, numeric operations,
read paths and reuse decisions under their recorded premises. The full
language and reuse relations for P1–P3 remain open.

[Packaged language evidence](evidence/release-integration-preview-language/manifest.json)

## Source inventory of the corrected preview

The corrected release inventory scans 71 Rust files and 19
schemas with the same scanner as the packaged preview. Source
bytes and scanner output match for 69 files. The archive replay
and Session catalogs were regenerated for the correction. The
new archive prefix constant accounts for the change from 614
to 615 declarations. The 2,016 callable entries and 56 prior
test bindings are preserved. The new regression and its
legacy journal fixture have their own source bindings.

The corrected resident host build and packaged Linux musl build
both account for the same 70 regular Rust files and eight
embedded fixtures. The additional scanner module is compiled
under the validation work feature. Three controls refused an
older source tree, a different binary and a missing replay
dependency. The published catalog retains the obligations for
whole-source correspondence.

[Corrected source catalog](coverage-release-corrected.json.gz) · [Compiler receipts and inventory reproduction](evidence/release-corrected-source-inventory/manifest.json)

## Derived values and their observed reads

The Core evaluator memoizes a derived value and its local reads under
the resolved definition, encoded arguments and evaluation phase. On
reuse it translates the retained reads using the current caller's
parameter mapping. A nested call maps the reads into the enclosing
frame before returning either success or an evaluation error. A
failed body contributes the reads it performed and creates no
successful cache entry.

Sixteen complete public records across profiles 0.7 and 0.8 passed
independent result and observation checks and exact replay. Equal
arguments at distinct aliases produced both caller reads with one
derived result for each definition. The before and after phases
preserved separate entries even when the write kept the same value.
The failing body retained its reads. The short-circuited body did
no work.

The original release refused the records from two separately compiled
changes in both profiles. One retained the numeric value and omitted
the second alias's read. The other retained the action result and
write but collapsed the derived entries across phases. All four
records were rejected by public replay.

Seven Lean statements passed fresh kernel replay. The model relates
nested parameter renaming, exact reads on cache reuse, frame
observations on error and phase-separated entries. The frozen compiler
projection rejected six changed control paths. The cache model assumes
exact results and local reads for the matching definition and arguments.
Full typed evaluation, representation and whole-observation composition
remain open under P2 and P6.

[Reproduction archive](evidence/release-derived-read-correspondence/derived-read-correspondence.tar.xz) · [Artifact manifest](evidence/release-derived-read-correspondence/derived-read-correspondence.json)

## Uniqueness and first failure across execution modes

Keep the historical uniqueness schedule for exact archived replay. Use
the complete ordered check for a new transition. Starting from a valid
parent with three distinct keys, a simultaneous edit can create a
duplicate in the second row and a division by zero in the third. The
complete scan issues an invariant refusal at the duplicate. The
historical same-key query reaches the arithmetic error.

The comparison covers six scenarios on profiles 0.7 and 0.8. The
corrected CLI exactly replays all 24 original decision records and
24 invocation envelopes from the two schedules. The same Boolean
result can still carry different query observations. Removing the
archived-mode guard in a separately compiled control changed the
fresh invariant refusal into an arithmetic error in both profiles.
The corrected CLI rejected both resulting records.

Seven Lean roots passed fresh kernel replay. The model establishes
Boolean agreement for fully computed keys under exact child coverage
and inheritance of the unchanged keys from a unique parent. The
counterexample covers first failure when evaluating a key can fail.
The compiler projection also rejected six altered branches. Full
observation equivalence would require an additional argument even
when every key is defined. The test packet changes no release source.

[Reproduction archive](evidence/release-uniqueness-first-failure/uniqueness-first-failure.tar.xz) · [Artifact manifest](evidence/release-uniqueness-first-failure/uniqueness-first-failure.json)

## Partial output and retry on the frozen CLI

The packaged CLI ran 36 partial-output trials across 12 cases covering
admission, evaluation, replay, reads, invocation and engine metadata.
Linux accepted the expected prefix, and the CLI returned status 3 when
the rest of the response could not be written. The engine metadata case
also returned status 3 when its JSON body fit and only the trailing
newline failed. A limit equal to the complete response size preserved
the original exit status and exact bytes in all 12 cases.

Five paths that write a diagnostics file or host record also ran with a
closed stdout pipe, then with both output pipes closed. All ten runs
returned status 3 and left the expected host artifact. Each healthy
retry delivered the original response with the same artifact bytes.
The packaged binary and tracked fixtures are pinned in the reproduction
archive. Whole P6 correspondence and interruption on deployment storage
remain open.

[Reproduction archive](evidence/release-frozen-cli-delivery/frozen-cli-delivery.tar.xz) · [Artifact manifest](evidence/release-frozen-cli-delivery/frozen-cli-delivery.json)

## Migration admission and ordered structural errors

The frozen migration IR 0.1 decoder reproduced its complete
structural diagnostics and admission results in
26,225 native cases across
25 ordered source and target module-wire
version pairs. The packaged CLI matched 1,400
of those cases byte for byte. The structural refusals covered
31 paths. Successful cases retained their
exact resolved documents, identities and summaries through decoded
admission and roundtrip.

The Rust compiler projection connects successful construction to the
ordered version, schema, list and closed-object gates. It also checks
that a decode refusal cannot enter semantic migration admission.
A fresh Lean kernel checked 74 route
certificates. Six changed compiler routes, an added graph edge and
a substituted proof were rejected. The projection preserves named
JSON, expression, type and container dependencies. Whole native
admission correspondence remains open under P1.

[Reproduction archive](evidence/release-migration-admission/migration-admission.tar.xz) · [Artifact manifest](evidence/release-migration-admission/migration-admission.json)

## Public Behavior model consumer

Behavior 0.15.0 at `8c0849fb82343ddf5a4dd99b5070ee985f8ebff0` was built in separate Python
environments against the published Core 0.16.0 and the selected Core.
The baseline reproduced the published fixtures for all 15
ordinary and 5 Safety model references. Both builds returned
the same full module wire documents, model behavior identities, and Safety
execution outcomes. The comparison checks the explicit Core commit fields
and independently recomputes the Safety inventory, validator and state
validation identities that depend on the pinned build. All other fields in
the captured receipts and Safety references match.

The unchanged downstream Python suite recorded 757 passes and
5 skips on published Core. Candidate `02936f349569b0e466331d2ed6f23a57bb824734` recorded
756 passes, the same skips, and one failure. The exact backend
manifest test counts three Rust default hooks as Python callbacks.
Existing Python backends still use their original `commit` and `record`
callbacks. An isolated adoption patch retains the exact Python callback
checks and verifies that the three reviewed Rust hooks have defaults.
All 12 targeted API, store conformance and read-replay checks
passed with the adoption patch. The downstream project still needs to
accept the patch when it adopts the Core candidate.

The Safety reference run exercised runtime examples with certification
disabled. Whole-source proof obligations, intended storage qualification
and independent release acceptance remain open.

[Comparison summary](evidence/release-model-consumer/summary.json) · [Consumer contract patch](evidence/release-model-consumer/consumer-backend-contract.patch) · [Raw receipts and checker](evidence/release-model-consumer/ecosystem-comparison.tar.xz)

### Full consumer run with the backend contract correction

The isolated checkout applied the Core pin and the backend contract
patch together. The complete Python suite passed 757 tests with
the same 5 skips as the published Core baseline. Test identities
and outcomes matched. The patched checkout used the same selected
native extension and CLI and reproduced the complete pre-correction
model and Safety output bytes. The two patches reproduced the tested
source changes when reapplied to the pinned upstream tree.

[Full consumer run manifest](evidence/release-model-consumer-adoption/manifest.json) · [Test receipts and checker](evidence/release-model-consumer-adoption/consumer-adoption.tar.xz)

### Consumer compatibility on the selected Core candidate

The public Behavior 0.15.0 tag at `8c0849fb82343ddf5a4dd99b5070ee985f8ebff0` matched all 836 files
in the test source archive. The isolated run rebuilt the native Python
extension from four Core crates at `3c5e126609f2c3785505667619fb3a4cffbfa5df`, changed the exact
Core and artifact pins, and applied the existing backend contract
correction. The full suite matched the published-Core baseline's
757 passes and five skips. It also matched 15 ordinary models and
five Safety runtime references after recomputing the identities that
include the new Core pin.

The original callback-manifest assertion failed with the selected
source for the same three default Rust hooks. The corrected assertion
passed in the full suite. The two retained patches reproduced the tested
consumer source changes.

[Selected consumer evidence](evidence/release-selected-consumer/selected-consumer.tar.xz) · [Receipt](evidence/release-selected-consumer/report.json)

## Consumer compatibility on the exact v0.17.0 preview

The isolated adoption of the published Behavior 0.15.0 consumer at
`8c0849fb82343ddf5a4dd99b5070ee985f8ebff0` rebuilt the native
extension against all four Core crates from the v0.17.0 preview
`57a6f053087b26e554daf79c4617479dbc2022bc`. The bundled CLI and
conformance fixtures matched the preview distribution digests.
The downstream Core pin check accepted the exact Git dependency.
The new Journal dependency uses the existing locked libc package.
All 105 non-Core packages retained their versions and sources.

The published Core 0.16.0 baseline and the preview each passed
757 Python tests with five identical skips in the previously qualified
suite. The Purchase Approval and WorkQueue suites each ran against both
builds after generating their Rust references. Across the two workflows,
each build passed 93 tests with seven identical skips. Both Rust
authoring paths reproduced the original workflow receipts exactly.
Full conformance completed all 39 Purchase Approval and 61 WorkQueue
checks. The reports differed only in the declared Core version and
commit fields. A fresh Python environment installed the preview wheel
and identified the exact tested extension and bundled CLI bytes.

All 15 ordinary models and five Safety runtime cases matched the
published baseline. The comparison updated the explicit Core version
and pin and checked the dependent Safety identities by recomputing
them from the retained inputs. It kept the complete lowered IR,
observations, diagnostics and runtime validation results in the
comparison. The five Safety runtime cases used lowering mode.

The isolated downstream patch updates the Core manifests and the
release-version expectation and applies the previously reviewed
backend contract correction. It reapplies to the published tree.
Whole-source correspondence, the intended-host deployment campaign
and independent final acceptance remain open.

[Consumer adoption patch](evidence/release-integration-preview-consumer/consumer-v0170-adoption.patch) · [Test evidence and manifest](evidence/release-integration-preview-consumer/manifest.json)

## Legacy read query failure replay

The repaired preview is `955b86227d2c04a648a508381511807786dc9631`, tree `ff8b5e69251ffc5ff1ff109e066347286261b53f`.
All 13 canonical quality gates and all four packaging checks passed on
this source. The first run passed the workspace tests and stopped when
the determinism gate could not find the isolated debug executable. After
linking that executable at the standard checkout path, the remaining
gates passed. The receipts cover 1,801 workspace tests and 143 consumer
tests. A subsequent package build matched all four preview files exactly.
[Canonical check receipts](evidence/release-read-recovery-canonical-check/canonical-check.tar.xz)
The resulting package passed all 91 independent read and standalone replay cases.
The previous package had five legacy read records missing a query universe.
The repair retains the rows needed to recompute the same failure.
The other 86 read records kept their original bytes.
[Repaired preview source](https://github.com/kallistoteles/behavior-ir-core/tree/955b86227d2c04a648a508381511807786dc9631) · [Independent read packet](evidence/release-legacy-read-recovery/independent-reads.tar.xz) · [Exact package](evidence/release-legacy-read-recovery/preview-package.tar.xz) · [Artifact checksums](evidence/release-legacy-read-recovery/SHA256SUMS)

The independent Lean model checked 13 cases on five standalone profiles
and two declared-read profiles. The native run retained 56 value records
and 35 error records. Every original read agreed with v0.16.0 and preview
`a654a15ee016754f1afd7bb98ba1cdd66a923f5b` on exit status and semantic result.
All five overflows during membership filtering keep the original diagnostics
and gain the exact rows needed for replay. Those records carry new identities
that bind their added evidence. The other 86 records match the original
stdout and stderr bytes and their original exit status.

The archived Store record was captured from the previous preview libraries.
Its regression verifies exact replay from the original historical Store rows.
All 18 original model read claims passed. Four changed-input controls were
rejected, covering row selection, first row and item failure order and an
overflow from a row that was originally excluded. The packet contains the
full native observations, the model and a runner for independent reproduction.
This covers the tested P2 read fragment. The general correspondence between
native Rust and the independent model remains open.

## Shipped source after the legacy read repair

The inventory binds 71 Rust files to the repaired preview. The resident and
Linux musl compiler inputs bind the same 70 regular files and eight embedded
fixtures. The remaining catalog entry is the optional validation-work module.
The 67 unchanged source catalogs, all 19 schemas and 56 linked test inputs
match the preceding preview. Four source catalogs and their related read
regression inputs are bound to the current source. The checker rejected an
old checkout, changed package bytes and a missing read compiler dependency.
[Current source inventory](evidence/release-read-recovery-correspondence/source-inventory.tar.xz)

An isolated build with captured compiler calls reproduced the four published
package files byte for byte. The complete comparison retains all 2,430
original Store items exactly or after source-span normalization and identifies
five new query-evidence items. The 119 selected Session bodies match exactly.
Of 108 unique archived replay bodies, 96 match exactly and 12 differ only in
source locations. The scoped profile check confirms that the module identity
guard uses the same original fields and that the generated profile,
prepared-read and reproduced-invocation clones copy the added flag. The Core
report records each changed compiler body. The complete P1–P8 roots remain
open. [Compiler correspondence](evidence/release-read-recovery-correspondence/compiler-correspondence.tar.xz) · [Compiler comparison report](evidence/release-read-recovery-correspondence/compiler-comparison.json)

## Public compatibility of the read recovery preview

The exact repaired package matched the previous v0.17.0 preview in all
433 original cases over 507 retained inputs. The comparison covers complete
stdout, stderr, statuses, the two side read records and 122 generated replay
checks. It includes all 106 immutable archive cases. Against the official
v0.16.0 results, 432 cases match byte for byte. The remaining case reports
engine version `0.17.0` with the same other fields. All ten independent
binding records match the official v0.16.0 outputs. The external consumer
passed 143 tests with the facade from the exact repaired source and its
packaged CLI. [Exact package comparison and prefix receipts](evidence/release-read-recovery-public-compatibility/public-compatibility.tar.xz) · [Summary](evidence/release-read-recovery-public-compatibility/summary.json)

## Exact retention rule for a failed read query

Six Lean theorems characterize evidence retention for a failed query,
standalone reproduction, repeated retention and the absence of new
failure evidence on historical and successful reads. In the model the
first failing candidate stops traversal and retains the earlier observed
prefix. The laws use the same typed query, candidate order and error
interpretation at capture and replay.

The recorded release compiler output provides corresponding evidence
for nine selected bodies. The checks trace the original request and error,
the equality guard for retaining rows, and the historical profile flag
through both prepared replay routes. Five changed compiled branches and
operands were rejected. The result covers the selected normal paths,
with Rust library and input-representation premises. Whole-source
correspondence remains open. [Model, compiled guards and reproduction](evidence/release-read-evidence-correspondence/read-evidence-correspondence.tar.xz)

## Language checks on the read-recovery preview

The shipped CLI reproduced the semantic results and exit status of all
1,139 frozen language cases. The 550 integer, 306 exact-rounding and 76
selective-evaluation cases match byte for byte. Of 207 membership cases,
198 match byte for byte and nine legacy errors add the exact input universe
and its resulting record identity. All nine recover the original error
when replayed from the new record. The original error fields and the
order of failures are preserved in this corpus.

The pinned Lean kernel accepted 99 roots and rejected eight substituted
proofs from the retained reference packages. The three archived native
checkers rejected all 31 changed controls. Of 75 archived compiler-body
occurrences, 39 match the release compiler output exactly and 33 differ
only in source spans. The three revised bodies match the excerpts already
checked for query evidence retention and prepared candidate isolation.
General P1–P8 correspondence remains open.
[Reproduction packet](evidence/release-read-recovery-language/language-recheck.tar.xz) · [Results](evidence/release-read-recovery-language/summary.json)

## Admission diagnostics on the read-recovery preview

The release CLI reproduced all 572 original calls in the 143-case module
admission corpus. Both linked native builds matched the complete original
reports and successful module projections. A new suite exercised all
120 field orders in each of the five wire profiles. In all 600 module
cases and 2,400 associated CLI calls the release returned the complete
expected refusal. Errors sort by file, line and code, and distinct
messages with equal keys keep their source order.

The exact release-linked compiler capture matched the two earlier public
report adapters and supplied four diagnostic-ordering bodies. The checks
trace the stable sort and the error payload through the completed normal
refusal path. Six fresh Lean roots establish ordering, stability,
payload preservation and absence of partial success given the stated
ordering and representation premises. Seven changed compiled projections
and a substituted theorem proof were rejected. Complete P1 remains open,
including native decoding and production of the full diagnostic vector.
[Reproduction packet](evidence/release-read-recovery-admission/admission-recheck.tar.xz) · [Results](evidence/release-read-recovery-admission/summary.json)

## Invocation observations on the read-recovery preview

The exact packaged CLI regenerated 150 frozen current envelopes byte for byte
and replayed all 150 archived and 150 current envelopes. Both native release
builds restored all 300 original rendered envelopes and their stored identities
through `InvocationRecord::from_replay`. Their complete returned bytes and
detached diagnostics agreed. Both builds also reproduced the original 783
ordered JSON comparison cases.

The archived model recheck passed its 25 route claims and seven model statements.
The current release-linked compiler capture supports 27 checked normal-path
claims over 15 selected bodies. These cover ordered comparison, retention of
original bytes, mismatch handling and reconstruction. Four changed compiled
projections and an added graph edge were rejected. The isolated local packet
reproduction completed successfully, including both native builds.

The stated compiler, comparison, representation and library premises remain.
Complete original-observation construction under P6 and whole-prefix replay
correspondence under P7 remain open. This local reproduction does not discharge
independent final release acceptance.
[Evidence and reproduction](evidence/release-read-recovery-observations/README.md) ·
[Results](evidence/release-read-recovery-observations/summary.json)
