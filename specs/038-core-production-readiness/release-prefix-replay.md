# Origin-to-endpoint replay on the frozen Core candidate

The checks bind the compiled Rust replay paths to source
`42003d56d72d38ef83177634b52a956372626cd4` and tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010`.

| Path | Checked property |
| --- | --- |
| Range validation | The compiled walk starts at position zero under one captured head. It checks each position, the full parent state, the previous record identity and the resulting position. It validates the archived record before advancing and requires the complete reconstructed endpoint and both requested state references to match. |
| Data and behavior reports | Successful data replay requires range validation and the exact reconstructed state. Behavior replay can work through a deferred data failure to locate a refusal. It can return success only after successful data replay and after exhausting the behavior walk. The action path checks the archived evaluation, observed facts, replay on recorded facts, reads and writes. The migration path requires the archived migration replay to succeed. |
| Reference-index replay | Successful data replay precedes rebuilding the reverse-reference index. Replay checks the original sorted delta and the stored incoming buckets at the relevant historical positions. [Reference replay checks](#rebuilding-the-historical-reference-index) |
| Archived policy | The event retains the genesis policy, original store and parent, canonical recorded time, and exact original authorization reference. [Archived policy checks](#checking-the-original-policy-and-authorization) |
| Committed command pages | Whole-event pages preserve duplicate intents and pin their cursor to the original history interval, including events with no commands and events that leave entity state unchanged. [Command occurrence checks](#counting-command-occurrences-in-pinned-history) |
| Historical snapshots | The snapshot names an exact state position and checks every supplied row under its creation schema. Command paging additionally compares each live version against the pinned archive. [Historical snapshots](#checking-snapshots-against-their-original-state-positions) |
| Legacy Session evidence | The audit consumes the validated transition range. Action evidence is checked against its bundle. Migration evidence is located under the exact record identity and checked against the exact migration and parent. The compiled checks require the original verification summary and authorization reference. |

The five compiler routes contain 1,458 reachable normal blocks. Nine changes
to the captured control flow were rejected, including a skipped link, a false
success after data failure, and acceptance of changed legacy evidence summaries.

Across eight native suites, 139 tests passed. Three existing stress tests
retained their ignored status.

Four Lean statements passed fresh kernel replay, with independently checked
types and eight examples. The model establishes exact chain construction,
the link between interval length and final position, and the requirement for
both data and behavior success. An empty prefix requires the same complete
endpoint. In the equal-state example, a different record identity is refused.

The native checks keep the canonical record and archive operations, exact
backend reads, standard iterator and equality behavior, data reconstruction,
and semantic evaluation as named dependencies. The Lean results establish
the prefix invariant under the modeled operations. The exact Rust-to-model
relation for the remaining semantic and data operations is still part of P7.
[Whole-Core correspondence](contracts/correspondence.md) · [Session establishment](release-session-protocol.md)

The [evidence archive](evidence/release-prefix-replay/prefix-replay-evidence.tar.xz)
includes the exact compiler excerpts, offline checker, Lean proof, and native
test receipts. Extract it and run `python3 -B native/verify_prefix.py`. The
[evidence index](evidence/release-prefix-replay/prefix-replay-evidence.json)
records the source bindings and the Lean version for the kernel replay.

## Replay compiler evidence on the corrected candidate

The release compiler re-emitted the replay bodies from corrected source
`5d4e3c5a577e9419ea7337163afbbe7a9889e3ef`. Across twelve archived
packages, 116 of 117 selected bodies matched the earlier native
evidence after removing only Rust source line and column spans. This
includes all fifteen prefix, report and legacy-audit excerpts, plus
the selected initialization, historical data, reference, migration,
command and snapshot routes. The migration application body matches
its earlier capture under the corresponding overflow setting. Its
compiler receipt identifies that separate profile.

The sole different body is the action-record reproducer changed by
the archived CommandIntents correction. A new compiler check follows
the facts copy and removal of stored query rows only on the standalone
archived 0.7 path with a non-`INVALID_INPUT` result and object facts.
Provider-backed reproduction keeps its own fact route. All nine
focused command replay tests passed, including the archived uniqueness
regression.

The unchanged prefix checker reproduced 1,458 reachable normal blocks
and the four retained statements passed fresh Lean kernel replay.
The separately stated types and examples passed and the substituted
proof failed. The rebind covers the selected bodies and their named
premises. Whole-source correspondence across all semantic and
repository dependencies remains open.
[Reproduction archive](evidence/release-frozen-prefix-replay/frozen-prefix-replay.tar.xz) · [Artifact manifest](evidence/release-frozen-prefix-replay/frozen-prefix-replay.json)

## Reconstructing the initial world for replay

The frozen replay reconstructs the live keys and every previously used
identity from the original genesis and events through the requested
starting position. The compiled checks show that creation adds to both
sets, removal changes the live set, and every live version is requested
at the exact starting position. A missing event or version refuses the
reconstruction.

Replay reads only the schema history through that position. Each stored
version selects its declaration under the schema in force at the
version's own creation position. An introduction at that position is
included. A later introduction cannot affect the lookup, and a missing
declaration in the selected schema does not inherit from an older one.

Twelve Lean roots passed fresh kernel replay. The model establishes exact
live rows and lifetime membership under the native iterator and version
lookup premises. Six compiled-route mutations and two modeled membership
mutations were refused. Five focused tests from the locked Nix build
passed, including equal-content histories with distinct lifetime facts
and Session refusal of a different valid branch. This covers the starting
world and declaration selection. P7 still requires the complete native
data, behavior and policy relation.

[Reproduction archive](evidence/release-replay-initial/replay-initial.tar.xz) ·
[Manifest](evidence/release-replay-initial/replay-initial.json) ·
[Verifier](evidence/release-replay-initial/verify-replay-initial.py)

## Applying an archived action's field writes

Data replay compares every write's old value with the row at the start of
the action. It collects new values in a private map. Multiple writes to the
same row preserve untouched fields and use the final assignment at each
written field. The model tests repeated fields to distinguish the two
maps. Admission and behavior replay still determine which bundles are
legal.

The compiled write stage skips a row whose resulting value equals its
starting value. It constructs each changed version from the checked next
revision, key, replay position and effective declaration. It checks the
entire ordered archived version vector, then reads each stored version by
its key and revision and checks full equality before updating the replay
working state. The projection uses the standard map, JSON object, iterator,
equality and Backend lookup contracts and treats the existing identity
calls as primitives.

Nine Lean roots passed fresh kernel replay, including the frame rule for
untouched fields, exact revision and position, and refusal when revision
is exhausted. Six compiler projection controls and two model changes were
rejected. Three tests from the locked Nix build passed, covering clean data
and behavior replay, stored values, and the original command-only commit
with no new entity versions. This evidence covers the field-write stage.
The lifecycle effects, evidence policy and behavior evaluator still need
their complete source correspondence for P7.

[Reproduction archive](evidence/release-replay-writes/replay-writes.tar.xz) ·
[Manifest](evidence/release-replay-writes/replay-writes.json) ·
[Verifier](evidence/release-replay-writes/verify-replay-writes.py)

## Applying lifecycle changes and advancing replay

Data replay applies lifecycle decisions to its private working rows after
field writes. Creation requires a new lifetime identity and constructs
revision one from the exact position, value and active declaration.
Removal consumes the live row, takes its last revision and content identity
from that row, and checks the archival retirement position. The lifetime
registry retains the identity.

The compiled guards compare the complete ordered creation and removal
vectors. Every recorded creation is checked against the stored revision-one
row. Replay then compares the full resulting state reference, obtains the
identity of the checked record, updates its running endpoint and increments
the count. The checked refusal routes cannot reach the action success count
or an accepted replay report. These checks cover admitted lifecycle
operations and the action completion route. The model uses the standard
map, vector, equality and archival lookup contracts, with state and content
identity calls as existing primitives.

Ten Lean roots passed fresh kernel replay. They include preservation of
lifetime membership through a batch, refusal of recreation after removal,
and exact archive, stored versions and endpoint on a successful completion.
Seven compiler controls and two model changes were rejected. Three tests
from the locked Nix build passed. The mixed fixture replayed 1,000
transitions through data, behavior and reference-index verification. P7
still requires the full archived validation and behavior relation.

[Reproduction archive](evidence/release-replay-lifecycle/replay-lifecycle.tar.xz) ·
[Manifest](evidence/release-replay-lifecycle/replay-lifecycle.json) ·
[Verifier](evidence/release-replay-lifecycle/verify-replay-lifecycle.py)

## Reusing validation of the same immutable action record

Data replay starts with an empty memo specific to the call. The range pass
can retain a successful v2 action check after archived validation, record
identity calculation and validation of the resulting history reference.
The memo covers positions after the requested start and holds at most
1,024 entries.

The data pass consumes the entry for the current position. It can reuse
the saved identity only when the weak reference upgrades and identifies
the same immutable allocation as the new backend read. Missing or expired
entries, and independently allocated copies of equal records, follow the
fresh check path. The default Backend method preserves the original
read and error behavior and allocates an owned copy for each returned
record. Memory and Journal can provide shared ownership. Data replay
requires the range pass to succeed before it returns an accepted report.

Nine Lean roots passed fresh kernel replay under the immutable allocation,
deterministic validation and standard library operation premises. The
compiled checks cover the memo producer, consumer, read adapters and final
range gate. Six changed compiled routes and two changed model routes were
rejected. For two original archived action fixtures, the actual release
library produced the exact archived report with both fresh and shared
allocation reads. Two existing history tests also passed. Archived policy,
behavior and the remaining backend premises are still part of P7
correspondence.

[Reproduction archive](evidence/release-replay-validation/replay-validation.tar.xz) ·
[Manifest](evidence/release-replay-validation/replay-validation.json) ·
[Verifier](evidence/release-replay-validation/verify-replay-validation.py)

## Reconstructing a migration under its target schema

Data replay determines the expected version keys from the live rows and
the changed declarations in the target schema. It requires the complete
ordered distinct key projection to match. It refuses a populated retired
type. The v2 candidate projection takes the first version for each key,
and the later version-validation loop visits every archived row.

For v2 records, the compiled route reconstructs the source declarations,
parent history reference, read set, write set and transformed entity list.
It compares field presence before converting absent old or new values to
wire nulls. Adding or removing an explicit null therefore still emits a
write. The field domain comes from the keys on both sides of the migration.

Every archived version is checked against the old row, the checked next
revision, the migration position, the target declaration and the exact
stored version. The working schema history receives the target declaration
set at this position with the exact migration record identity. The caller
checks the resulting state reference before advancing its replay endpoint.
The checked model uses the standard collection, JSON representation,
backend lookup and existing identity operation contracts.

Thirteen Lean roots passed fresh kernel replay, with eight compiler
controls and two changed model routes rejected. Three tests from the
locked Nix build passed. They cover more than one schema generation in a
history of at least 1,000 positions, v2 explicit null with the exact
preceding schema, and an original signed 0.9 migration. This packet
covers the data projection and its completion guards. P7 still requires
complete archive evidence and behavior correspondence.

[Reproduction archive](evidence/release-data-migration/data-migration.tar.xz) ·
[Manifest](evidence/release-data-migration/data-migration.json) ·
[Verifier](evidence/release-data-migration/verify-data-migration.py)

## Re-executing the archived migration

Behavior replay selects the migration and module pair by the archived
migration identity. Core checks that the pair matches the admitted source
and target schemas and behaviors. Store reconstructs the complete source
universe from the committed parent position and passes it to the
migration. The compiled Core route decodes that universe, checks source
rules, evaluates requirements, transforms selected rows and checks target
rules before returning a product. Rows of unchanged types carry over
with their original values.

Store compares the complete ordered requirement outcomes and the keyed
map of migrated values to the archived results. For v2 it also prepares
the migration for the archived history reference using historical
purpose, compares the full prepared candidate with the archived one and
runs the existing archived evidence check before accepting.

Eleven Lean statements passed fresh kernel replay, with nine compiler
controls and two changed model routes rejected. Seven tests from the
locked Nix build passed. They cover archived migration replay with
and without its required definition, the exact previous schema,
stable row identities, and refusal at source and target rule boundaries.
The model uses named decoding, rule evaluation, transformation, archive
representation and evidence operations. The guards and data flow were
checked on the frozen Core and Store code. The evaluator's full semantic
refinement and P7 composition remain open.

[Reproduction archive](evidence/release-behavior-migration/behavior-migration.tar.xz) ·
[Manifest](evidence/release-behavior-migration/behavior-migration.json) ·
[Verifier](evidence/release-behavior-migration/verify-behavior-migration.py)

## Re-executing the archived action

Behavior replay selects the archived behavior version and the schema
established at the committed parent. Store rederives the action for
historical purpose. It uses full validation at the parent position and
checks the snapshot identity for record 0.8. Each entity parameter with
a state or read role must be covered by the active declaration and
refer to the exact live row at that position. The compiled historical
route avoids the current prepared snapshot and promotion paths.

Core chooses the execution profile from the decoded archive. In Store
reproduction the actual parent supplies the facts. In the separate
standalone check the archived record supplies them. The compiled guards
require exact decision reproduction, agreement with the archived facts,
the standalone check, and complete matching write and read sets. The
v2 route additionally checks the reproduced decision's archived evidence
before it advances. A behavior replay report still requires successful
data replay.

Ten Lean statements passed fresh kernel replay. Eight changes to the
compiled routes and two changes to the models were rejected. Six native
tests from the locked Nix build passed. They cover query replay,
archived record 0.5, command occurrences in record 0.7, signed record
0.8 evidence, an action followed by a schema change, and the original
0.10 verifier archive. The models use named strict decode, value
comparison, evaluator, backend and evidence contracts. Complete
refinement of those operations and P7 composition remain open.

[Reproduction archive](evidence/release-action-replay/action-replay.tar.xz) ·
[Manifest](evidence/release-action-replay/action-replay.json) ·
[Verifier](evidence/release-action-replay/verify-action-replay.py)

## Rebuilding the historical reference index

Reference replay first requires successful data replay. It reconstructs
the reverse-reference index from the starting rows and checks incoming
buckets at the requested starting position. Across a migration, old
references are read under the source module and new references under
the target module. An update contributes the difference between the
two edge sets. Creation contributes additions and removal contributes
drops.

The compiled walk checks the exact sorted delta before applying it.
It compares each touched target's stored and rebuilt incoming sets at
that transition's position. At both endpoints it checks the union
of live identities and rebuilt index targets. An emptied bucket stays
in the checked domain after its last edge is dropped. A false data
result, different archived delta or relevant historical bucket
mismatch prevents a successful report.

Twelve Lean statements passed fresh kernel replay. They establish exact
add/drop membership, relation reconstruction after sorting and the
composition of checked touched buckets with the repository frame law.
Nine compiler controls and two changed model routes were rejected.
Five tests from the locked Nix build passed. They cover creation,
retargeting, removal, migrations, 1,000 mixed operations and rejection
of current-only answers to historical index requests.

The model assumes exact row-to-reference projection, complete deltas
and unchanged stored answers for untouched targets. The native check
follows the actual data, schema, delta, update and comparison routes.
P7's complete archive and physical backend correspondence remains open.

[Reproduction archive](evidence/release-reference-replay/reference-replay.tar.xz) ·
[Manifest](evidence/release-reference-replay/reference-replay.json) ·
[Verifier](evidence/release-reference-replay/verify-reference-replay.py)

## Checking the original policy and authorization

Range validation compares the event's policy and version with the
original genesis policy. It compares the archived bundle identity and
validates the recorded commit time. The action path also checks the
bundle's evaluated parent and store. For trusted archives the candidate
must name the same store, and the context is parsed under the execution
policy in its trusted evidence.

Actions and migrations use their respective authorization requirements.
An archive with optional authorization and no supplied evidence must
have an absent context and authorization reference. Supplied evidence
is checked even under an optional policy. The trusted route checks
the recorded time against the context, calls the existing archive
validator and compares the resulting original authorization reference
with the event. The reproduced decision and migration routes call the
profiled checker with historical purpose.

Ten Lean statements passed fresh kernel replay, with seven compiler
controls and two changed model routes rejected. Six native tests from
the locked Nix build passed. They cover original signed action and
migration histories, exact recovery, independent context and migration
preparation. This evidence checks policy selection and use of the
archive validator. The model takes the existing parser, identities and
validator as named operations. Complete policy verifier correspondence
and P7 composition remain open.

[Reproduction archive](evidence/release-archived-policy/archived-policy.tar.xz) ·
[Manifest](evidence/release-archived-policy/archived-policy.json) ·
[Verifier](evidence/release-archived-policy/verify-archived-policy.py)

## Counting command occurrences in pinned history

The read-only command stream captures a head and resolves both requested
endpoints as full committed history references. It checks the entire
selected interval with data replay, verifies the materialized endpoint
snapshot and compares the live versions with the original history before
returning a page. An equal state identity alone cannot stand in for a
different history record.

Each page counts whole events. It uses the lesser of the remaining
events and the request limit, and constructs the next cursor from the
same captured history. Command-free events and migrations still
advance that cursor. Deliberate repetitions produce separate history
events. Exact retries recover the original occurrences.

The checked archive decoder supplies each intent to the canonical bag
constructor. Encoding order retains every entry. The stream starts a
new counter map per event, groups by the checked intent identity and
increments once per occurrence. Each returned occurrence retains the
unchanged intent and uses the original store, record, intent identity
and multiplicity index as its existing identifier inputs. The earlier
proof covers stable ordering of the archived bag. [Archived command ordering](status-719-archived-intent-bag.md)

Thirteen Lean statements passed fresh kernel replay, with eight compiler
controls and two changed model routes rejected. Eight native tests passed
from the locked Nix build. They include archived 0.7 pages, current
0.8 duplicates, exact retries, unchanged-state commits, and a pinned
page resumed after a later commit. The model establishes exact counts,
counter bounds, per-event identity inputs and cursor bounds. It uses the
standard sort and collection contracts and existing identity primitives.
Full P6 and P7 correspondence remains open.

[Reproduction archive](evidence/release-command-occurrence/command-occurrence.tar.xz) ·
[Manifest](evidence/release-command-occurrence/command-occurrence.json) ·
[Verifier](evidence/release-command-occurrence/verify-command-occurrence.py)

## Checking snapshots against their original state positions

The verifier obtains the committed state at the requested position.
It takes the captured state at the head. For an earlier position it
takes the successor event's committed parent. A future position is
refused. The schema walk follows the original migration parents and
orders the declarations by their activation positions.

The verifier checks each supplied version's content under the
declaration at its creation position. It folds the checked identities
and compares the resulting state identity with the original. This
result establishes the snapshot's state binding. Event lineage and
whole-version equality have their own checks.

Before returning commands, the paging path validates its pinned
history and replays its data. It verifies the materialized snapshot,
then compares the live rows against the latest versions recorded up
to that endpoint. The row key and complete version must match when
a row has a recorded version. A seed row must have revision one
and creation position zero.

Ten Lean statements passed fresh kernel replay. The projection from
the frozen Store build covered seven functions and rejected seven
changed checks. Five native tests passed. An independent native caller
loaded exact versions before and after the migration in both original
0.9 and 0.10 archives, matched the full original replay reports, and
verified that neither probe changed its repository.

The laws model the position, row and version checks. They use the
existing content and identity operations and the lawful Store-written
archive and schema lineage. Complete source correspondence and
physical P7 support remain open.

[Reproduction archive](evidence/release-snapshot-verification/snapshot-verification.tar.xz) ·
[Manifest](evidence/release-snapshot-verification/snapshot-verification.json) ·
[Verifier](evidence/release-snapshot-verification/verify-snapshot-verification.py)

## Fresh-process replay across a schema change

The frozen release libraries reopened two archived journals, one each under
wire profiles 0.7 and 0.8. Each journal has 11 committed transitions. Position
6 renames an optional reference field while preserving a separate optional
identifier field. The independent expected endpoints and original journal
bytes come from the reference-delta campaign. [Reference-delta fixtures](release-reference-delta.md)

All 78 intervals per profile passed data, behavior and reference-index replay.
The 468 reports include empty intervals and intervals on either side of the
migration. A missing migration or target schema produced the first divergence
at position 6 in the relevant replay path. The public Session opened at the
expected head and refused both an incomplete migration archive and a prior head.
All 26 journal files, including the writer locks, retained their exact bytes.
Reference-index replay was exercised through its Store API.

The native release-mode state property matched full reevaluation in 10,000
generated sequences with seed `42382213`. The test ran for 1,464 seconds.
The replay and property checks cover these fixtures and generated sequences.
The general Rust correspondence and production-host durability remain release
criteria. [Release decision](release-candidate.md)

The [evidence archive](evidence/release-schema-replay/schema-replay-evidence.tar.xz)
contains the exact input journals, replay reports, test receipt, source and
harness. The offline check recomputes the report expectations from the retained
historical references and checks the journal and receipt bindings. [Verifier](evidence/release-schema-replay/verify-schema-replay.py) · [Evidence index](evidence/release-schema-replay/schema-replay-evidence.json)

```sh
python3 -B verify-schema-replay.py schema-replay-evidence.tar.xz schema-replay-evidence.json
```

## Historical invocation authority across native backends

The probe links the optimized candidate libraries and exercises the
public Store replay route across 24 cases with direct and audited
backends. Local Core matches still require Store's original coordinate
and history checks. Core header failures and reproduction differences
return before Store reads. A later position, a different store and
divergent content at the same position each return a mismatch, while
the original historical invocation can replay after the head advances.

Two command-only commits retain equal content and distinct history
positions. The second parent is refused on the lagging backend despite
equal content. Both captured invocations replay at the appropriate
parent after the commit sequence, including on reopened Journal.

The traced cases inject 167 individual backend errors without losing
the original error category or reading past the fault. The schema
controls in memory and Journal reproduce a later history fault with the
correct schema and establish that the earlier schema refusal takes
priority in the incompatible case. The audits observe zero writes, and
both sets of original Journal files retain their complete bytes.

Fourteen supporting Lean statements pass a fresh kernel. The scope
includes the ordered authority and error model and the actual replay
cases on these native backends. Whole P7 composition and qualification
on the intended production storage remain open.

[Store replay authority evidence](evidence/release-store-replay-authority/store-replay-authority.tar.xz) · [Artifact manifest](evidence/release-store-replay-authority/store-replay-authority.json)

## Exact Session and command endpoints across sibling histories

An independent in-memory execution captures the expected origin and
endpoint before the candidate Journal is created. Two legitimate
Journals have equal state coordinates and distinct committed events.
Data and behavior replay validate the sibling history at the shared
state coordinate. Session rejects a checkpoint from the sibling and
accepts its own complete expected head. It also refuses an older head,
an invalid origin position or missing historical program evidence.
An empty prefix still checks both origin and current program validity.

Command pages refuse a sibling's start or end reference. Identical
command intents retain two distinct committed occurrences, and a
previously pinned page remains byte-exact after a later append.
The established Session continues through the next real command and
retries a partially delivered response with the original bytes and one
publication. A cooperating Journal writer commits at the last head
read of an otherwise valid establishment. The moving head causes
`SESSION_HISTORY_MOVED` even though the state content is unchanged.

Eleven Lean statements pass fresh kernel replay, including the complete
endpoint rule, final head check and the pinned prefix rule. The native
audit links the exact Session admission order for the ordinary and
interleaved Journal routes. Full P7/P8 correspondence and physical
production storage qualification remain open.

[Session endpoint authority evidence](evidence/release-session-endpoint-authority/session-endpoint-authority.tar.xz) · [Artifact manifest](evidence/release-session-endpoint-authority/session-endpoint-authority.json)

## Historical migration authority after verifier upgrades

The candidate reproduced the original migration reports and recovered
the exact previously committed events from verifier 0.9 and 0.10 on
memory and reopened Journal. Recovery returned the original event as
already stored. The same archived evidence was refused for fresh
publication from the captured genesis. Missing migration descriptors and
an incompatible current program also failed Session establishment.

For the legacy path, the packaged CLI and pinned Z3 actually verified
the migration. The existing authorizer produced the external package.
Both backends refused missing support, support filed under the wrong
event and approval from another parent. The exact support established
the reopened Journal while preserving every original file. A legal
optional-policy migration that recorded no approval established without
supplemental evidence.

Ten Lean statements pass fresh kernel replay, including the rules for the
exact archive slot and the separation between recovery and fresh
publication. A substituted proof and a model that treats archived
approval as fresh authority were rejected. Complete P7/P8 correspondence
and qualification on the intended production storage remain open.

[Historical migration authority evidence](evidence/release-session-migration-authority/session-migration-authority.tar.xz) · [Artifact manifest](evidence/release-session-migration-authority/session-migration-authority.json)

## Continuing genuine v0.12.0 Store history

The tagged v0.12.0 producer exported full Store documents from
independent in-memory repositories. The current backend loaded the
trusted fixture exports into private Journals. Fresh Session processes
established the original origin and exact endpoint before continuing.

The legacy fixture contains two changing actions evaluated with the
older uniqueness schedule. The v2 fixture contains two command-only
events with the same state identity and different history identities.
Each fixture also retains a refused invocation. The published v0.12.0
CLI reproduced all six original invocations against their parent
snapshots. The corrected CLI and Store replayed all six exactly.

The corrected Store verified the original data and behavior prefixes
and refused to let the original origin stand in for the current head.
It then appended one new action per Journal with complete
resulting-state validation. A fresh process recovered each exact
reply. All original Journal files remained byte-identical across
continuation, and the four earlier command occurrences retained their
identity and multiplicity.

In a separate v2 edit with uniqueness, the tagged Store refused to
build a candidate because its own observed facts did not pass the
old validator. The test packet preserves the refusal. The v2 history
in this experiment uses the command-only events the older Store
actually accepted.

[Reproduction archive](evidence/release-store-upgrade/store-upgrade.tar.xz) · [Artifact manifest](evidence/release-store-upgrade/store-upgrade.json)

## Paging the command stream after restoring a Journal

The frozen release returned the same complete 660 command pages from
the original Journal and a restore onto a second ext4 volume. Those
pinned pages remained identical after another action advanced the
restored head. The independent page model used the ordinary InMemory
responses, transition identities and ordered command intents. It
compared whole pages, including cursor and completion fields and
every occurrence identity.

A second continuation had the same state and position at a different
history record. Both stores rejected requests that substituted the
other branch's head. The two ordinary command-only events retained
all four command occurrences with distinct identities. Each event
starts its own two-entry multiplicity sequence. The native run also
checked empty intervals, the default through head, request limits
and cross-store, reversed and future intervals.

Four Lean theorems establish that joined pages equal the ordered
positions under the summed limit. When the total reaches the pinned
end, the full flattened occurrence list is preserved. The fresh
kernel accepted the four roots. A changed page width and a different
kernel term were rejected. These laws use the prior independent
occurrence model. The compiled run supplements the source checks
with restored and continued histories. Complete native P6/P7
correspondence remains open.
[Reproduction archive](evidence/release-restored-command-pages/restored-command-pages.tar.xz) · [Artifact manifest](evidence/release-restored-command-pages/restored-command-pages.json)

## Pinned replay during a concurrent schema migration

A cooperating Journal process published the original position-6
migration while a separate reader replayed the older fixed prefix.
The migration renamed two live reference edges from `Order.customer`
to `Order.buyer`. On each wire profile, the native harness scheduled
the writer immediately before every backend read in each normal trace.

The 1064 runs cover data, behavior,
reference-index and transition replay over three intervals, including
an empty interval, and snapshot verification. The 0.7 profile ran
580 schedules and the 0.8 profile ran
484. Each operation returned the complete
original result. The reader subsequently saw the new head and the
exact earlier history reference. The Journal retained its original
prefix files and added only the exact archived migration event.

The evidence exercises one legal append under the ordinary Journal
storage premises. Whole-source P7 correspondence and deployment-device
qualification remain open.

[Reproduction archive](evidence/release-replay-during-migration/replay-during-migration.tar.xz) · [Artifact manifest](evidence/release-replay-during-migration/replay-during-migration.json)

## Constructing the exact history at a captured head

A strict capture binds the corrected candidate's `history_with_head`
method to the same Store source used by the Session preparation
checks. The reader compares the compiled routes against independent
expected results and verifies the exact requests and values at the
backend and identity boundaries. [Preparation head checks](release-session-protocol.md#current-head-checks-around-preparation)

The 968 committed-event cases exercise the first event,
later events, the maximum supported position, missing records and
conflicts between two failures. The lookup uses the requested position
and its exact predecessor. It checks the resulting reference against
the captured head when the positions coincide. The
672 origin cases exercise empty, one-row and
two-row seeds, both genesis formats, and errors in seed construction.
Legacy reconstruction reads each original stored seed value.
Trusted-v2 reconstruction reads the values from genesis. The compiled
routes supply each complete seed content in order to the identity
boundary and preserve the first reported failure.

The 58 distinct event traces passed a fresh Lean kernel check of the
read order and completeness of successful reconstruction. The
checks reject a changed predecessor position and a substituted proof.
The backend, identity and validation operations retain their named
contracts. Full P7 and qualification on deployment storage remain open.

[Reproduction archive](evidence/release-frozen-history/frozen-history.tar.xz) · [Manifest](evidence/release-frozen-history/manifest.json)

## Historical read replay authority

At `02936f349569b0e466331d2ed6f23a57bb824734`, Store resolves the recorded position before entering
historical read replay. The compiled Store route binds the schema, checks
the snapshot and verifies history in that order. The exact
`refused_request` branch runs after those checks. Ordinary reads reach
evaluation through the checked bindings branch, then compare the complete
reproduced evidence.

Core checks the admitted module's behavior identity, semantic profile and
serialized representation. A transport refusal reaches its receipt only
after complete reproduction matches and the parser confirms the original
transport refusal. The compiler checks follow successful edges through
error branches and loops in the normal control-flow graph.

A fresh Lean 4.30.0 kernel checked 23 path statements from the
selected Rust compiler output. When an isolated Rust build swapped snapshot
validation and history verification, the original ordering statement failed.
The fresh kernel also rejected a substituted theorem proof. All 98
existing Core and Store replay tests passed on that source.

The correspondence here covers the order of the normal replay branches.
The representation of historical state and bindings, completeness of the
checked prefix and equality of all original observations remain open under
P7 and its prerequisite relations.

[Compiled routes, Lean certificate and test receipts](evidence/release-read-replay-authority/read-replay-authority.tar.xz) · [Artifact manifest](evidence/release-read-replay-authority/manifest.json)

### Binding the recorded read position

The compiled route reads the store, state and unsigned position from the
recorded locator. It checks store identity before reading the head, admits
the head position itself and passes the exact requested position into
historical state lookup. Earlier positions use the predecessor carried in
the successor record. The selected state reference supplies the position
to history verification and the Store fact provider, including checks of
whether an identity has already been used.

The composition proof establishes that a successful selection preserves
the requested position and claimed state under the indexed predecessor
contract. The history check compares both coordinates, including when
state content has the same identity at multiple positions.
The bridge from the actual backend's records to the indexed predecessor
contract remains an obligation of complete P7.

A fresh Lean 4.30.0 kernel checked 32 statements covering the
compiled route and the numeric and state-reference relation. An isolated
Rust build tightened the future-position bound to exclude the head. It
compiled, then failed the inclusive-bound statements and the existing
native read replay test at that position. The fixture-corrected source passed all
24 native history tests. The fresh kernel also
rejected a substituted proof.

[Position proof and test receipts](evidence/release-read-replay-authority/read-position-binding.tar.xz) · [Artifact manifest](evidence/release-read-replay-authority/read-position-binding.json)

## Session establishment after an archive read failure

The packaged 0.17.0 preview refused Session establishment in all 24
cases where a committed event read returned a temporary I/O error or
reported a missing record. The probe covered every position of a
three-event Journal, both archive reads in data replay, and the 0.5
and 0.8 wire profiles. The middle event leaves the state identity
unchanged and advances the history identity.

After the read was available again, each case established the exact
independently expected origin and head in the same Store and after
reopening the Journal. All original files kept their complete bytes.
The first read reports failure to verify the canonical range. The
second reports the specific event position. Two independent probe
processes returned identical receipts.

[Reproduction archive](evidence/release-establishment-archive-reads/establishment-archive-reads.tar.xz) · [Manifest](evidence/release-establishment-archive-reads/manifest.json)

## Historical replay after a legacy source relocation

The tagged v0.12.0 Store accepted two actions with the same behavior
identity. A source rename between actions changed the filename retained
by the original 0.6 decision records. The v0.17.0 preview replayed the
data and each single-event interval with its original source. It refused
the two-event Session prefix with either source under the shared
behavior-version key.

The correction adds optional exact record entries to the existing
historical module map. Use the event's `HistoryRef::record` with the
`record:` prefix. The ordinary behavior-version entry remains the
default. Each action still goes through data integrity checking, complete
historical evaluation, and exact comparison of the archived evidence.

The rebuilt candidate established the mixed-source history using either
version as the default with the other supplied for its exact event. It
also established using two exact event entries. Four incomplete or
incorrect source selections were refused. Journal files kept their
original bytes. The new regression passed on the candidate and failed
on the packaged preview at the recorded source-location difference.
Using the corrected Linux musl libraries, a Session then appended a
new event and reproduced the ordinary Store's exact event and reply.
A separate process recovered the original response without appending.

The candidate passed all 13 canonical quality gates and all five
release stages. The script gate was rerun on the same source with the
pinned ripgrep binary after the first invocation could not locate it.
The rebound device collector reproduced and reviewed
11 saved recovery cases using the corrected native libraries. Host latency, physical interruption recovery, whole
P1–P8 correspondence and independent acceptance remain open.

[Reviewed source](https://github.com/kallistoteles/behavior-ir-core/tree/a654a15ee016754f1afd7bb98ba1cdd66a923f5b) · [Reproduction archive](evidence/release-legacy-source-relocation/legacy-source-relocation.tar.xz) · [Manifest](evidence/release-legacy-source-relocation/manifest.json)

## Archive selection correspondence on the corrected preview

A fresh release build reproduced all four distribution files byte for
byte. Its complete Core compiler capture also matched the original
preview. Of the 117 archived replay dependency entries, 90 were byte
exact and 23 differed only in compiler source spans. The archived
evidence policy closure matched after its compiler ordinal moved.
The three remaining entries all refer to the corrected
`replay_behavior_with` body. The 119 Session and MigrationSession
bodies matched as well, 36 byte for byte and 83 after compiler source
span normalization.

The corrected body check traces the record-specific lookup and the
behavior-version fallback. It follows the selected module into the
original decision and evidence checks. It also checks the continuation
and final success guards. Six mutations were rejected. A separate Lean
model covers seven selector and acceptance laws which passed fresh
kernel checking. Full P1–P8 correspondence remains open.

[Reproduction archive](evidence/release-corrected-replay-source/packet.tar.xz) · [Manifest](evidence/release-corrected-replay-source/manifest.json)

## Archive read recovery on the corrected mixed-source preview

The corrected release libraries reproduced all 24 original
establishment receipts for the 0.5 and 0.8 wire profiles. Another
36 cases used the tagged v0.12.0 Journal with the two Decision 0.6
events from different source filenames. The probe failed each
event read during range validation, data replay and behavior replay.
It exercised both a temporary I/O error and a missing record under
each of the three valid source selections.

Every case refused establishment and retained the original Journal
bytes. Once the read recovered, the same Store and a separately
reopened Journal established the independently expected history and
prepared the byte-exact ordinary Store response. The late behavior
read reported the affected event as missing for either failure.
Two native processes and a separate rebuild produced identical
receipts. The predecessor package reproduced the first 24 receipts
and then refused the mixed-source retry on the archived filename
difference.

[Reproduction archive](evidence/release-corrected-archive-retry/packet.tar.xz) · [Manifest](evidence/release-corrected-archive-retry/manifest.json)

## Whole Store compiler capture of the correction

The two complete Store captures contain 2,426 and 2,431 items.
The comparison matched 2,425 items in order, together with the
payloads in their neighbouring allocation listings. It preserved
2,292 bodies byte for byte and matched another 133 after ignoring
compiler source coordinates and applying the four documented
closure ordinal changes. The complete Core captures match byte
for byte.

The one changed existing Store body is `replay_behavior_with`.
The five new compiler items are its three archive-selection
helpers and two constants. Four controls were rejected, covering
a changed body, changed allocation payload, incorrect closure and
reordered item. The result localizes the native source changes.
The full correctness roots still need their separate premises
and proofs.

[Comparison, capture receipts and controls](evidence/release-corrected-store-capture/manifest.json) · [Changed selector checks](#archive-selection-correspondence-on-the-corrected-preview)

## Independent state reconstruction at isolated prefixes

The corrected release's Linux musl Store and Session paths
reproduced the independent Lean sequence for wire 0.6 and 0.8.
Each path accepted seven transitions and retained four responses
without a transition. The reference model computes outcome, live
rows, used identities and the command bag across the complete
sequence. A create refused by a population limit leaves its
identity available. Removing a previously accepted row leaves its
identity used, and a later attempt to reuse it is refused.

The two final accepted operations keep the same state and
produce distinct history records. The wire 0.8 history retains
six command occurrences across those records. The packaged CLI
replayed all 22 complete invocation records. Fresh Journal
processes recovered all 22 original responses and diagnostics
with no append. The old accepted response cannot authorize
continuation from the current head. An older valid history
reference carrying the same state identity also fails Session
establishment against the current Journal.

Sixteen fresh Session processes each acquired an isolated
checkpoint, including genesis in both profiles. Each copy was
captured before the later writes and carried the exact inventory
at that position. The process received the expected origin and
its own endpoint, verified the prefix and reproduced its
independent state and exact command stream. The entire retained
file inventory matched before and after the fresh reads.

The independent model supplies the selected semantic projection.
The in-memory Store route supplies the full original record and
history identities used for native comparison. Three controls
reject a lost used identity, a lost command occurrence and
continuation granted by an older acceptance. Whole P7 and P8
correspondence and interruption qualification on the intended
device remain open.

[Reproduction archive](evidence/release-corrected-independent-prefix/independent-prefix.tar.xz) · [Manifest](evidence/release-corrected-independent-prefix/manifest.json)

## Mixed-source history through a schema migration

The two original v0.12.0 Decision 0.6 events were followed by a
current schema migration and a target action on the corrected
preview. The migration renamed a populated field and preserved the
values across the schema change. Ordinary Store and checked Session
publication produced the same complete events and Journal bytes.
The Session also reproduced both original replies.

A new process checked all 15 contiguous intervals, including the
five empty intervals. Each of three valid source maps reproduced
the behavior on every interval, giving 45 behavior reports. The
first missing historical source, missing migration, or missing
target module was reported at its own position. Session
establishment required the exact current endpoint. Fresh recovery
from the migration checkpoint and the final action returned the
same bytes without appending.

Both the retained corrected build and an independent rebuild
produced identical receipts. The predecessor refused the legacy
prefix before preparing the migration. The evidence binds this
mixed history and continuation to the corrected source. The full
P7 proof and intended device qualification remain open.

[Reproduction archive](evidence/release-corrected-mixed-migration/packet.tar.xz) · [Manifest](evidence/release-corrected-mixed-migration/manifest.json)

## Isolated prefixes on the read recovery preview

The native probe was rebuilt against the exact repaired preview's musl
libraries. Fresh runs for wire 0.6 and 0.8 reproduced the earlier complete
receipt byte for byte, including 16 isolated checkpoints with their own
expected origins and endpoints. All 22 retained original responses replayed
with the shipped CLI. The controls rejected a removed used identity, a
removed duplicate command and an altered continuation permission. The
comparison covers the frozen sequence and exact outputs. The complete P7
and P8 relations remain open. [Exact package comparison and prefix receipts](evidence/release-read-recovery-public-compatibility/public-compatibility.tar.xz)
