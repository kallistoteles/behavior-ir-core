# Prepared view checks on the Core release candidate

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4` and
tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. These checks extend the
[Store snapshot reuse evidence](release-snapshot-reuse.md) to the contents
of the prepared views. The candidate runs the existing implementation.

The optimized compiler capture checks these paths.

| Path | Checked behavior |
| --- | --- |
| Apply a prepared child | Require the parent epoch. Remove templates for changed keys before installing typed views and incoming templates. Rotate the epoch after the changes. |
| Issue a prospective child | Require the ordinary transition to return `ALLOW` and supply the matching prepared parent and output slot. Refuse prepared children with removals. |
| Run child rules | Merge parent and created keys by the compiled ordering comparison. Use a retained template only for an unbound row with a template and a successful initialization. Respect preflight refusal. |
| Evaluate direct selected count | Take the prepared count route only for a direct selection with zero removals. Preserve the required membership observation and reject duplicate creations and arithmetic overflow. Use ordinary member evaluation on the fallback route. |

The checker rejected eight altered captures. The controls covered wrong and
retained epochs, removals, stale templates, templates on changed rows, missing
membership observations, overlapping creation and failed row preflight.

A fresh Lean kernel checked four separate model results. Merging sorted rows
preserves the canonical order. Under the bounded addition premise, the old
selected count plus accepted additions equals the count over the merged rows.
Edited rows select the replacement template, and positive existence
observations remain true under additions. The replay checked eight examples
and rejected a substituted proof.

Fifty-seven optimized native test executions passed with zero ignored. They
include the prepared-view suite in two configurations, with three additional
tests in the validation-work configuration, and the Store reuse, commit fault
and command history suites. The Store integration suite includes exact
comparison with the ordinary path, repeated edits, and provider fallback.

The model assumes exact container order and membership, well-formed prepared
parent views and consistent interpretation of row values and observation
payloads. The packet checks the listed compiled routes and leaves the
complete native dependency and view relation and its composition with
language and Store semantics open. See [P3 and the release requirements](contracts/correspondence.md).

## Canonical resulting-state rows and first failure

The frozen compiler capture follows ordinary evaluation through the
complete parent rows, removal filter, updated bindings and typed ID check.
It checks that new rows enter the same ordered map and that the ordinary
path reports materialization errors before starting row rules. Prepared
evaluation uses its ordered traversal only with no removals. Both paths
call the same evaluator for edited and created rows, which passes the same
failure flag to invariants before constraints. The checker inspects 251
reachable normal blocks across four functions and rejects eight edited checks.

Five admitted native cases compare complete records, diagnostics and
observed facts and fields. In two cases both an edited and a created row
would fail. Reversing their roles still makes the newline ID precede the
space ID in decoded order. Other cases verify the interleaving of new and
untouched rows, the first failure after earlier successful rows, and exact
evaluation after a removal. The successful reusable child was also applied
and its resulting row values were compared with an independently specified
map.

The capture gives scoped evidence for the actual evaluator on the frozen
tree. Full correspondence still requires the value decoder, map library
and provider representation premises, plus their composition with the
remaining Core semantics.

[Manifest](evidence/release-child-order/child-order-evidence.json) ·
[Evidence archive](evidence/release-child-order/child-order-evidence.tar.xz) ·
[Offline verifier](evidence/release-child-order/verify-child-order.py)

## Reproduce the checks

Verify the archive against the manifest and extract it into a new directory.
Run the checker with Python assertions enabled. Use Lean 4.36.0-rc2 with the
compiler commit in the manifest.

```sh
python3 -B native/verify_views.py
python3 -B native/lean/reproduce.py --lean /path/to/lean
```

The packet contains the compiler invocation and native test receipts. With
the restored candidate and pinned runtime available, `native/acquire.py`
and `native/retest_views.py` repeat those steps. The manifest binds the full
compiler output, the archived extracts and the eight source paths.

[Evidence manifest](evidence/release-prepared-views/prepared-views-evidence.json) · [Replay archive](evidence/release-prepared-views/prepared-views-evidence.tar.xz)

## Local validation over an edited child

For a child with additions or replacements, every unchanged row keeps its
own data and every previously present reference target is still present.
When the exact parent was validated and all checks meet these local
premises, skipping unchanged rows drops only empty diagnostic lists.
Evaluating the edited rows against the combined child therefore preserves
the complete ordered list of validation errors and its first error. The
model also checks that a missing field on a replaced row stays missing.

The corrected Store candidate builds one changed-row map from the
record's new versions and creations. Its entity, field and existence
lookups use that map first. It passes the changed rows and the same
overlay to Core's ordinary snapshot validator, then propagates the
ordered failure or constructs a pending validation. The guard excludes
global invariants and restricts row predicates. The earlier parent and
integrity checks supply the parent and reference premises.

Nine model statements and their dependencies passed fresh Lean 4.30
kernel replay. The evidence binds 15 optimized compiler bodies, rejects
eight targeted compiler changes and records 24 passing native tests.
The native cases include simultaneous creation and reference resolution,
a comparison with an independently reconstructed whole child, and
ineligibility for the local path on deletion or a global query.

The model assumes a faithful row validator, exact parent and edit
representations, and canonical row order. The source-bound checks cover
this Store route. The prepared global-count route and the complete P3
correspondence remain open.

[Reproduction archive](evidence/release-local-overlay/local-overlay.tar.gz) · [Artifact manifest](evidence/release-local-overlay/local-overlay.json)

## Exact direct-selection count and observations

The corrected Core capture shows that a prepared direct selection counts
parent rows and adds each fresh key of the selected type in the resulting
state. It uses checked addition and takes the ordinary membership route
on removal, overlap, machine-size overflow or an ineligible query. The count branch
calls the ordinary parent-query observation helper before returning the
numeric result. That helper reads a matching observation from the memo
or records the canonical parent members, with empty captures for direct
selection. Both count routes use the same signed integer conversion and
recorded operand path.

The model shows that replacements preserve the selected identities
when their bound keys agree with the parent. It derives the child
count from the rebuilt membership, covers selected-key overlap and the
machine bound, and establishes the same result and observations as the
ordinary route under the named representation premises. Parent facts
keep the parent members while the operand reports the resulting count.
Eight model statements and two independently written expected types
passed the Lean checks. Nine changes to the eight captured compiler
bodies were rejected.

The external fixture compared complete decision records, observed facts
and field reads in 12 runs over profiles 0.7 and 0.8. The cases cover an
empty selection, creation at and above the limit, creation of a different
entity type, rebinding, deletion through the ordinary route and canonical
parent key order. In the limit refusal, the first invariant receives the
exact child operand and the next invariant is skipped. All 15 corrected
prepared-evaluation tests also passed.

The proof uses the exact parent universe, complete typed keys, canonical
map and set iteration and a valid memo for the same query instance.
General dependency and complete P3 correspondence remain open.

[Reproduction archive](evidence/release-selected-count/selected-count.tar.gz) · [Artifact manifest](evidence/release-selected-count/selected-count.json)

## Prepared view carry after publication

The corrected action route builds raw and typed rows from the same
bound and created values. Row templates use the matching parent facts
and simultaneous creations for positive reference checks. Installation
requires the exact parent generation. It writes the raw child rows,
invalidates old templates for edited keys, installs the typed rows and
fresh templates, then switches to the child's generation.

The Store applies the carry only after the backend reports an applied
commit. It matches the accepted child and cached parent and requires
unique ownership of both updated views. It discards the cache on a
failed prepared update. It clears the old checked result before
updating Store facts and installs the new identity last. A retained
old slot can answer a lookup only for its exact identity. Obtaining
its prepared view also requires the same facts owner.

The model establishes raw and typed encoding agreement and preservation
of row content and positive existence observations for retained templates.
The prepared child and the Store's written rows agree when the extra
prepared entries are unchanged bound rows. The model also checks
template invalidation, stale generation refusal and exact history
lookup even when the underlying row content stays equal. Eight Lean
statements and two independent expected types passed. Twelve captured
compiler bodies were bound and ten changed compiler controls were rejected.

The external fixture compared complete decisions, facts and fields across
14 sequential successful operations and two refusals in profiles 0.7
and 0.8. The fixtures include retaining an untouched reference,
simultaneous target creation and retargeting, removal of an optional
reference, and a no-op which still advances the private generation.
All 42 attempts to apply a foreign, reapplied or sibling child were
refused. The 24 corrected Store reuse tests also passed.

The model requires exact parent and committed write representations.
Template observations are modeled through row content and positive
presence. Full template traces, general observation composition and
the complete P3 relation remain open.

[Reproduction archive](evidence/release-prepared-carry/prepared-carry.tar.gz) · [Artifact manifest](evidence/release-prepared-carry/prepared-carry.json)

## Composed validation and carry

One fixture now changes a row and a reference and checks a global count
before advancing the prepared view. The whole sequence compares the
Journal and InMemory Stores with ordinary Core, including complete
decisions, bundles, facts, stored events, reference indexes and history
after Journal reopen. A second native build reproduced the archived
fixture output byte for byte.

Both profiles 0.7 and 0.8 accepted six operations and refused two.
Each carried five prepared children, rebuilt after a removal and refused
a stale commit. The count cap and absent target each produced the
expected first failure. The absent target stopped evaluation before
the count. A no-op preserved state identity and advanced history.

Six kernel-checked theorems combine the earlier row, reference, count
and carry models over the same edit. They preserve first refusal,
positive target validity and the count bound. Applied publication
installs coherent raw and typed rows equal to the Store writes and
refuses the previous generation. The model assumes exact row, key,
edge and committed-write representations and covers a positive
replacement and creation overlay.

[Reproduction archive](evidence/release-composed-transition/composed-transition.tar.gz) · [Artifact manifest](evidence/release-composed-transition/composed-transition.json)

## Prepared state and dependency evidence on the corrected candidate

The native compiler comparison tied the earlier prepared-view,
snapshot-reuse and dependency excerpts to corrected source
`5d4e3c5a577e9419ea7337163afbbe7a9889e3ef`. Their selected bodies
matched after removing source line and column coordinates. This
retains the evidence for the original subjects, checked child state,
exact dependency predicates and ordinary fallback decisions.

The same report reran the local-overlay, direct-selection count,
prepared-carry and composed-transition verifiers against the frozen
source. The three capture-dependent verifiers consumed complete native
compiler outputs with the expected bindings. The committed fixture
results remained the inputs to their proof replay. No new runtime
behavior is inferred for dependencies outside their named scopes.

The full packet contains 72 matching MIR excerpts across the reuse and
Journal packages. The 17 verifier commands included fresh kernel replay
of 66 statements. The complete native dependency and transition
relations required by P3 and P8 remain open.
[Reproduction archive](evidence/release-frozen-store-correspondence/frozen-store-correspondence.tar.xz) · [Artifact manifest](evidence/release-frozen-store-correspondence/frozen-store-correspondence.json)

## Ordered aggregate and membership fallback

A same-schema program primes the prepared Store with direct counts. An
admitted second program then updates a row, adds or removes a row, and
checks an ordered 64-bit integer sum of the active rows. The prepared
engine supports the first program. The second program uses ordinary
evaluation with its own behavior identity.

The release libraries at `02936f349569b0e466331d2ed6f23a57bb824734` passed 264
transitions per run across wire profiles 0.7 and 0.8, both integer bounds
and all six canonical orders of the three original rows. The warmed
Journal, cold InMemory Store and ordinary Core agreed on the complete
decision. The Stores agreed on the bundle, commit, stored event and head.
The ordinary evaluation also retained the detached first-error diagnostics
and query membership for each comparison. The separately opened Journals
reproduced the exact head, state and archived Data and Behavior replays.

There were 216 commits and 48 first-overflow refusals per run. In 24
refusals a later contribution would have brought the final sum back into
range. The later count guard was skipped and the Journal files stayed
byte identical on each refusal. Forty accepted no-ops preserved state
identity and advanced history identity. The two runs retained identical
decision reports and Journal files.

After extracting the archive, run `python3 -B verify.py .` to recompute
signed prefixes and check the recorded query membership and Journal files.
The checker rejects a final-sum-only result, changed query membership and
a refusal with an advanced head. This fixture covers a composed P2/P3
boundary. Complete source correspondence remains open.

[Native fixture and retained products](evidence/release-ordered-query-fallback/ordered-query-fallback.tar.xz) · [Manifest](evidence/release-ordered-query-fallback/manifest.json)

## Prepared row observations on the selected source

The selected source uses a prepared row only when the operation removes
nothing. Its template records the successful active trace and the trace
for an already stopped row. At consumption, a stopped row appends the
skipped trace. An active row also merges fields, operands and existence
facts. A bound target is resolved by the live evaluation environment, so
template use does not insert a provider observation for that target.

The release evidence checks 17 named normal paths in the compiler output
and six statements for a separate observation model. The latter covers
positive facts for accepted synthesized references, optional absence,
insertion of fresh keys, the bound-target filter and the skipped row's
unchanged observation maps. The kernel rejected a control that switched
the bound-target branch in a copy of the compiler excerpt. On this source
the 12 default prepared tests and all 15 with work instrumentation passed,
including complete record and fact comparison and unchanged-row reuse.

The source-path checks and model cover these named boundaries. Complete
native payload equivalence, dependency completeness, map representation
and P3 composition remain open.

[Reproduction archive](evidence/release-prepared-template-observations/prepared-template-observations.tar.xz) · [Artifact manifest](evidence/release-prepared-template-observations/manifest.json)

## Prepared reuse on the corrected v0.17.0 preview

All 72 earlier prepared-view, dependency, snapshot and Journal
compiler excerpts match the complete package captures at
`a654a15ee016754f1afd7bb98ba1cdd66a923f5b` after removing
compiler source coordinates. A fresh kernel checked 31 statements
across the retained overlay, count, carry and composition models.
The verifier refused both an omitted and an incorrectly paired
native excerpt.

The corrected host and Linux musl libraries each reproduced the
existing 264-transition ordered-aggregate campaign byte for byte.
The warmed prepared Store switches to ordinary evaluation for
the second behavior under the same schema. The two builds preserve
the complete observations, the 216 accepted commits and the 48
first-overflow refusals. In 24 refusals the final sum would have
been in range, which checks that the original ordered error is
preserved. The Journals and both replay routes match the recorded
results.

These checks rebind the scoped reuse and fallback evidence to the
corrected preview. The full actual-source P3 and P8 relations
remain release requirements.

[Reproduction archive](evidence/release-corrected-prepared-correspondence/packet.tar.xz) · [Manifest](evidence/release-corrected-prepared-correspondence/manifest.json)

## Prepared reuse on the read-recovery preview

The package captures at `955b86227d2c04a648a508381511807786dc9631` match all 72
selected prepared-view, dependency, snapshot and Journal bodies after
source-coordinate normalization. A fresh Lean 4.30.0 kernel checked 31
statements from the scoped models. The excerpt checks refused both
omission and incorrect pairing.

The host and Linux musl builds both reproduced the same 264-transition
prepared-to-ordinary fallback campaign byte for byte. Each run retained
216 commits, 48 ordered overflow refusals and 40 accepted operations that
kept state identity while advancing history. The 24 refusals whose final
sum would fit still preserved the first overflow and the original Journal.
This rebinds the scoped evidence to the current package. Complete P3 and P8
correspondence remains open.

[Reproduction archive](evidence/release-read-recovery-closeout/prepared-reuse.tar.xz) · [Compiler matches](evidence/release-read-recovery-closeout/compiler-matches.json) · [Native receipt](evidence/release-read-recovery-closeout/fallback-receipt.json)

## Isolating prepared candidates on the read-recovery preview

On both native builds of the v0.17.0 read-recovery preview, the wire 0.7
and 0.8 fixtures checked requests interleaved at the same parent. The
two prepared programs had the same schema and different invariants.
The same input was allowed by one and refused by the other. Evaluating
the other program before commit preserved the retained candidate's
original decisions, facts and journal event. A second schedule changed
only the input to the same action and also preserved the original
candidate's intent.

Moving a rule's source location preserved the behavior identity and
the canonical refusal bytes. It changed the original diagnostic from
line 10 to line 300, exactly matching ordinary evaluation in each
program. A publication that kept state identity advanced the history.
The earlier candidate was refused as stale. Fresh evaluation at the
new exact parent committed the intended operation once. In both profiles
all five committed events matched the cold reference and survived reopen
with exact data and behavior replay.

Fourteen bodies from the exact package captures bind the snapshot to
its full history, schema, wire source and validation profile. They
also check ownership of the resident facts and the checked evaluation's
source, epoch and complete decoded request. The reproducer also checks the normal path
through complete decision comparison. The projected gates matched
16 snapshot and 128 checked-result combinations. A fresh Lean kernel
checked six statements. Three changed compiler passages and a
substituted proof were refused.

The checks establish the projected guard behavior under the named
source, equality, evaluation and library premises. Complete native P3
and P8 correspondence remains open.

[Reproduction archive](evidence/release-read-recovery-reuse-isolation/candidate-isolation.tar.xz) · [Verification summary](evidence/release-read-recovery-reuse-isolation/summary.json) · [Checksums](evidence/release-read-recovery-reuse-isolation/SHA256SUMS)
