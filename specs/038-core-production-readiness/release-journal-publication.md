# Journal publication checks on the release candidate

Candidate `42003d56d72d38ef83177634b52a956372626cd4`, tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010`.

| Path | Checked result |
| --- | --- |
| In-memory commit product | 18 normal exits cover ordinary and migration products, the original parent, the exact version/removal/reference inputs, and error precedence. |
| In-memory application | Four exits cover refusal, a moved head, publication error, and success. Only acknowledged publication reaches the version and removal updates, reference application, original record append, and final head update. |
| Journal lock and cache scope | Five lock exits and four cache exits preserve the regular-file check, pass the refreshed cache into the callback with both guards held, and reset the cache on returned error. |
| Journal commit adapter | Three checked forwarding bodies and two publication callback exits preserve the exact commit arguments and propagate the writer result. |
| Journal byte publication | Eight wrapper exits and thirteen writer exits cover destination checks, validation before staging, exclusive staging ownership, exact byte writes, file sync, rename and directory sync in order. A failure after ownership permits cleanup of the staging path. |

All seven controls were rejected, including a moved head reaching the callback,
a changed record product, a metadata error treated as absence, and reversed
rename operands. The native Journal suite passed all nine tests. A traced rerun
passed all nine again and counted 72 forced worker exits. The suite also covers
an uncertain response after rename and exact retry.

[Evidence archive](evidence/release-journal-publication/journal-publication-evidence.tar.xz) · [Checks and checksums](evidence/release-journal-publication/journal-publication-evidence.json)

Extract the evidence archive and run `python3 -B publication-replay/verify_publication.py`
from its root. Compare the output with `publication-replay/publication-checks.json`.
The archive binds the strict compiler captures to the exact source spans and
retains the native test receipts and process exit trace. The normal-return
checker models the named Rust collection, mutex, file and result operations.
Direct Aeneas translation stopped on each capture. Its receipts are included.

## Cache reconstruction

Strict extraction of the actual refresh body passed. The checker covered
seven entry routes and nine loop cases on each of the resident and fresh
paths. Cache creation uses the original genesis, head, seed and references
from position zero. Each step reads the checked successor of the cache head
and forwards the original parent, event, head and derived products. Only
`Applied` continues. The three changed controls for initialization position,
successor selection and a moved head were rejected. A fresh run passed all 28
native Journal integration tests.

Aeneas emitted identical per-step bodies for both routes. The generated
bodies retain the named read, product projection and Memory operations as
external inputs. Both combined reader captures reached the memory limit.
Their receipts are included.

The reader alone passed strict extraction and all 11 normal-exit checks.
The checker follows the bytes from the bounded file read through UTF-8 and
closed decoding, then requires successful file sync and directory sync before
accepting the decoded entry. It checks refusal of nonregular files and detects
changes that accept oversized entries or treat other open errors as absence.
Direct Aeneas translation of this generic reader stopped on its function type.

Run `python3 -B journal-refresh-scoped/verify_refresh.py` from the extracted
archive and compare the output with `journal-refresh-scoped/refresh-checks.json`.

## Exact transition serialization

The pinned native compiler's intermediate representation covers eight
normal-return paths through the transition writer and five decisions in the
fallback validator. The writer selects retained bytes only after the Hashed
input and envelope checks. The fallback constructs the original record and head,
then requires closed decoding to reconstruct both before staging. Three altered
routes were rejected.

The retained-byte envelope has four checked entry outcomes and nine checked
loop cases. They cover the eligible placeholder, ordered fields, exact record
byte insertion, field separators and serialization errors. Two altered paths
were rejected. The checks use the named JSON and Rust library operations.
The broad translation of the writer hit its memory limit. Strict extraction
of the envelope succeeded. Direct Aeneas translation stopped at an early
return from the loop and the generic JSON callback. The archive retains
both tool outcomes.

An independent encoder reconstructed all 682 warmup and measured transition
envelopes from the original reference observations and matched the actual
published bytes. It also checked the canonical encoding, parent continuity
and frozen file bindings for 976 entries across the six guest trials.

[Serialization evidence archive](evidence/release-journal-serialization/journal-serialization-evidence.tar.xz) · [Checks and checksums](evidence/release-journal-serialization/journal-serialization-evidence.json)

Extract the archive and run `python3 -B journal-refresh-scoped/verify_envelope.py`
and `python3 -B journal-refresh-scoped/native-writer/verify_writer_ir.py`.
The included `audit_published_journal.py` reproduces the byte comparison when
given a completed run directory from the [qualification kit](evidence/release-candidate-qualification/qualification-kit.md).

## Creation and recovery support

The pinned native compiler's intermediate representation also covers the
Journal creation call, the generic document writer and validator, and save
and load for both recovery record types. Creation submits the exact genesis,
head, seed and reference relation to the in-memory backend. Only confirmed
first creation can publish position zero. The generic writer validates the
closed and typed document before staging it.

Both recovery lanes validate the original operation ID before acquiring the
cache. They read the original operation name and publish only when it is
absent. An exact match acknowledges the existing document. A different
original returns an error. Five controls were rejected, including a failed
ID check reaching the cache and an existing genesis publishing again.
All nine process tests and 28 integration tests passed in a fresh run.

The [serialization archive](evidence/release-journal-serialization/journal-serialization-evidence.tar.xz)
also contains the support checks. Run
`python3 -B journal-refresh-scoped/native-writer/verify_support_ir.py`
from the extracted directory.

## Competing Session processes

Two independently opened Session processes prepared against the same full
history reference in each trial. The native harness used the frozen release
libraries, the public Rust facade and the guest ext4 Journal. Each operation
updated a counter and produced two identical command intents.

| Schedule | Trials | Observed losing attempt |
| --- | ---: | --- |
| Different originals with either writer released first | 2 | Head moved |
| Different originals with both writers released before waiting | 4 | State conflict |
| Same original and operation ID | 2 | State conflict |
| Different requests with the same operation ID | 2 | Support write refused |

Exactly one event was published per trial. A fresh process recovered its
original response and both command occurrences, with distinct occurrence
identities and no new publication. All 46 Journal, recovery-support and lock
files kept their original bytes. In all six trials with distinct operation
IDs, the other writer's request remained in its original support record and
recovery refused it against the competing event.

A state conflict was observable even when the requests and operation ID were
identical. Checked recovery under that ID recognized the already-published
original and returned its response. The two ID-reuse trials with different
requests preserved the accepted original's support.

These process schedules supplement the injected interruption cases and the
repository proof. The intended production storage and interruption model
remain separate requirements. [Production release acceptance](release-acceptance.md)

    python3 -B verify-journal-race.py journal-race-evidence.tar.xz journal-race-evidence.json

[Verifier](evidence/release-journal-race/verify-journal-race.py) · [Evidence archive](evidence/release-journal-race/journal-race-evidence.tar.xz) · [Evidence index](evidence/release-journal-race/journal-race-evidence.json)

## Archived ext4 block cuts on the frozen candidate

The current release libraries recovered the original action on all 34
images from the [ext4 block-write capture](status-196-ext4-block-cut-recovery.md).
The controller verified each reconstructed image against the original
image digest, replayed the ext4 journal on a disposable regular-file copy,
and extracted the original Journal entries. The frozen public Session
recovery ran in a fresh process against those extracted files.

| Recovered files | Images | Observed outcome |
| --- | ---: | --- |
| Neither support nor event | 16 | Refused the absent ID and preserved the parent. |
| Support only | 16 | Retried once and delivered the exact original response. |
| Support and event | 2 | Delivered the exact original response without appending. |

Every before-and-after authoritative file matched the baseline. Both
controls rejected an accepted image with missing support or an altered
retained response and preserved the published event. These experiments
use an earlier block trace with the current release recovery functions.
The target host still needs its own interruption qualification for
the advertised filesystem and storage stack.

[Reproduction archive](evidence/release-block-cut-replay/block-cut-replay.tar.xz) ·
[Manifest](evidence/release-block-cut-replay/block-cut-replay.json) ·
[Receipt verifier](evidence/release-block-cut-replay/verify-block-cuts.py)

## Archived migration images in both Journal formats

The frozen release recovered the expected migrations from 164 images
in the [ext4 migration capture](status-197-migration-block-cut-recovery.md).
Each of the Legacy and v2 fixtures supplied 34 logged prefixes and 48
incomplete-write images. The replay matched the original image digests,
ran ext4 journal recovery on private copies, and passed the extracted
files to the frozen Session implementation in fresh processes.

In each format, 40 images retained the original parent alone, 40
retained support and retried the migration once, and two delivered the
already accepted result without appending. The successful cases compared
the original migration response, complete event and history, and
continued from the expected target program. The six refusal controls
covered missing support, an invalid retained binding and an omitted
historical migration. The authoritative Journal files matched their
recorded before-and-after contents in every case.

The archived v2 workload uses the existing `none` evidence policy.
Deployment-device interruption tests and the whole-repository proof
remain open.

[Reproduction archive](evidence/release-block-cut-migration/migration-cut-replay.tar.xz) ·
[Manifest](evidence/release-block-cut-migration/migration-cut-replay.json) ·
[Receipt verifier](evidence/release-block-cut-migration/verify-migration-cuts.py)

## Migration with required approval

The frozen release also replayed all 82 images from the
[approved migration capture](status-198-signed-migration-recovery.md),
including 34 complete block prefixes and 48 incomplete-write images.
The test exercised its existing Ed25519 verification through the public
migration recovery path. Forty images kept the original parent alone,
40 retained support and retried the migration once, and two delivered
the original accepted response without appending.

Each recovered operation confirmed authenticated evidence and produced
the expected event, exact response, all 256 original target rows and a
ready Session at the exact migrated head. The before-and-after Journal
files matched the archived results. Missing support and a missing
historical migration were refused. This replay covers the single approval
policy exercised by the archived fixture. The device qualification must
still run under the interruption model of the intended storage stack.

[Reproduction archive](evidence/release-block-cut-signed/signed-cut-replay.tar.xz) ·
[Manifest](evidence/release-block-cut-signed/signed-cut-replay.json) ·
[Receipt verifier](evidence/release-block-cut-signed/verify-signed-cuts.py)

## Source order and persistence at an interruption

The checked Journal compiler capture supplies the order of the two writes,
file sync, rename and directory sync. The Session projections separately
check 2,880 action routes and 2,888 migration routes. Both require a
successful support write before attempting the event publication.

At each cut in the captured writer order, a visible final name contains
the original bytes under the named filesystem and device premises. A
completed file sync preserves the complete bytes, a completed directory
sync preserves the final name, and a rename before that directory sync
can survive or disappear. The composed result requires exact recovery
support to survive whenever the dependent event survives.

A fresh Lean kernel checked ten roots, including the writer result,
source call order and support preservation. Swapping rename and file sync,
removing the directory sync, and allowing either Session to commit after
failed support all made the corresponding checks fail. The proof uses
the captured call boundaries. Full P5 still requires composition with
the concrete reader, writer lock, backing device and remaining native
representation relations.

[Reproduction archive](evidence/release-journal-cut-proof/journal-cut-proof.tar.xz) ·
[Manifest](evidence/release-journal-cut-proof/journal-cut-proof.json) ·
[Verifier](evidence/release-journal-cut-proof/verify-cut-proof.py)

## Reconstruction after reopening a Journal

The frozen reader projection covers eleven exits. A decoded entry reaches
refresh only after a bounded read of the original file, closed decoding,
file sync and directory sync. Only the original NotFound route returns an
absent entry. The refresh projection covers seven entry routes and nine
loop routes after either initialization or warm-cache entry. Each successful
iteration reads the checked successor of the current head and applies its
exact parent, event, new head, versions, removals and references.

The optimized Store captures establish position agreement for action and
migration writers. Both use the same checked successor in the event and in
the state reference cloned into the event and head. This supplies the
position premise for original Store-written Legacy records as well as v2.
The remaining read and storage premises are those of the deployment contract.

The checked composition extends the original prefix by exactly one position
per accepted entry. A normal terminal read requires a missing successor.
A refresh or callback error clears the private cache before returning,
and a successful callback only sees the rebuilt head. The lock and
Memory product checkers are included in reproduction.

A fresh Lean kernel accepted twelve roots. Four altered control routes
and four altered native constructor projections were rejected. These
checks cover the original Store publication and recovery path with the
named I/O, decoding and Memory operations. Whole-repository correspondence
and deployment-device qualification remain open.

[Reproduction archive](evidence/release-journal-refresh-proof/journal-refresh-proof.tar.xz) ·
[Manifest](evidence/release-journal-refresh-proof/journal-refresh-proof.json) ·
[Verifier](evidence/release-journal-refresh-proof/verify-refresh-proof.py)

## Noncommitting observation support across I/O and process failures

The corrected release libraries exercised 36 interruption scenarios on
guest ext4 through the public Session and Journal. The six baseline
observations cover a successful read, a typed binding refusal and an
evaluated division-by-zero error under both legacy and trusted-v2 genesis.
The independent packaged CLI agreed on the complete bytes and diagnostics.
For the current evaluated error, recovery retained the detached source
location with the original answer.

| Boundary | Cases | Recovery result |
| --- | ---: | --- |
| First write, second write, file sync or rename returns an I/O error | 24 | The saved observation is absent. A fresh process records the same observation once, then exact recovery delivers it. |
| Directory sync returns an I/O error after rename | 6 | The saved file is visible. A fresh process restores and delivers the original bytes and diagnostics. |
| Worker exits after confirmed support and before an answer | 6 | A fresh process restores and delivers the original bytes and diagnostics. |

The trace verifies that each injection hit the intended support call. A
returned support error left Session quarantined with the original
observation. Every route preserved the complete genesis and position zero,
created no event or commit receipt, and finished with the same authoritative
filenames and bytes as its uninterrupted baseline. Recovery reproduced the
original response using the release's actual Journal reader.

These are I/O error and process-exit observations on guest ext4. The intended
production device still requires its own interruption qualification.

[Reproduction archive](evidence/release-observation-barriers/observation-barriers.tar.xz) · [Artifact manifest](evidence/release-observation-barriers/observation-barriers.json)

## Creation and first recovery after Journal I/O errors

An external fixture linked the corrected release libraries and invoked the
public Store and Session on the actual Linux Journal. It tested both
legacy and trusted-v2 genesis, using an account that references a customer.

| Observed boundary | Cases | Result |
| --- | ---: | --- |
| Either staged write, file sync or rename returns an error | 8 | No genesis becomes visible. A new process can publish the original creation once. |
| Directory sync returns an error after rename | 2 | The exact genesis is visible and the caller receives the original I/O error. |
| Both the writer's directory sync and classification read's file sync return errors | 2 | The caller receives an I/O error and the exact renamed file remains available for a later reader. |
| A fresh open or exact create retry fails a reader sync after the double failure | 8 | The attempt returns an I/O error. A later successful reader completes both syncs before returning the original genesis. |
| A process exits after acknowledged creation and before replying | 2 | Opening and retrying recover the same position zero without rewriting the genesis. |

The trace confirms the actual Linux calls and their results. Every
creation route continued from the independently expected origin,
committed the same first action as the InMemory reference, and recovered
the exact response without appending. An equivalent creation after that
commit preserved the advanced head. A different valid initializer was
refused. Genesis, event and operation support bytes matched the
uninterrupted Journal for each profile.

The experiment uses guest ext4 and observes visible files after I/O errors
or a process exit. Device interruption and whole-repository source
correspondence remain release gates.

[Reproduction archive](evidence/release-genesis-journal-barriers/genesis-journal-barriers.tar.xz) · [Artifact manifest](evidence/release-genesis-journal-barriers/genesis-journal-barriers.json)

## Recovery when the filesystem is full

The probe uses the optimized libraries from candidate `02936f349569b0e466331d2ed6f23a57bb824734` and a
private 4 MiB Linux tmpfs. Preallocating an ordinary file exhausts the
available blocks. The actual kernel write then returns ENOSPC. Separate
runs covered initialization, recovery support, event publication and
response delivery for actions, refused invocations and migrations.

Each of the two runs exercised 14 scenarios. Five scenarios
wrote 4,096 bytes to a staging file before the kernel refused the next
write. The Journal removed the staging file and left the failed publication
absent. When support had already been published, its exact bytes remained.
When delivery failed after commit, the published event remained intact and
Session retained its original response for delivery to a fresh sink.

After freeing the blocks, retries matched the original reply, head and full
Journal inventory byte for byte. Fresh processes recovered the same results
without appending. The recorded-result checker verified both syscall traces
and rejected a changed error code. Physical interruption qualification on the
intended ext4 storage remains open.

[Native probe, raw writes and verification](evidence/release-journal-enospc/journal-enospc.tar.xz) · [Manifest](evidence/release-journal-enospc/manifest.json)

## Evidence from the deployment device

For the interruption test in the [deployment runbook](../../docs/production.md#backup-restore-and-incident-procedure),
record the filesystem, mount options, storage and cache configuration, and
the host's interruption method. Keep the expected complete origin, parent,
operation ID, event and original response outside the device under test.
Use the deployed write and recovery entrypoints for creation, actions and
migrations under the advertised profiles.

Retain the recovered Journal inventory before retrying. An independently
recorded successful acknowledgement requires the committed event and its
original recovery support to survive together. For an interrupted attempt,
compare the recovered state with the independently retained parent and
committed result. When only support survives, recover at the expected parent
and verify one exact publication on retry. When the complete event
survives, recover the original response without appending. The archived
runs above give concrete receipts for all three cases.


A read-only [receipt reviewer](inputs/verify-device-recovery.py) now
checks the before and recovered inventories against the independent
reference. Supply the actual acknowledgement status, full recovered
head and response bytes. The reviewer distinguishes an absent attempt,
support that permits one exact publication on retry and an existing
publication that must preserve its files. Compare the receipt together
with the recorded interruption method, filesystem and mount, and the
native recovery log.

### Review saved Journal files directly

Keep separate, quiesced copies of the Journal before the Core recovery
attempt and after it. Use the same independently prepared
`expected.json` as for `review`. In `observed.json`, record only
`source` (the observed commit and tree), `acknowledged` (the externally
observed acknowledgement), and `head` (the actual complete recovered
history reference or null for an absent creation).

```sh
python3 -B specs/038-core-production-readiness/inputs/verify-device-recovery.py \
  review-snapshots expected.json observed.json before-recovery/ after-recovery/ \
  --reply recovered-response.json
```

Omit `--reply` when recovery returned no reply. The reviewer binds the
actual Journal files and reply bytes and applies the same checks as
`review`. It rejects unexpected Journal filenames and oversized entries
before reading their contents. Preserve the recorded device and mount
configuration, interruption method, and acknowledgement separately with
the captured snapshots.

Six native recovery cases at `02936f349569b0e466331d2ed6f23a57bb824734` reproduced the original
decisions with both review entrypoints. Across wire profiles 0.7 and 0.8,
an absent operation published nothing, a support-only operation
published its exact original event once on retry, and an accepted
operation returned its original reply without appending. The test
rejected an old history head with the same state and a changed reply.
These are guest snapshot-restore checks. The production gate uses
physical interruptions on the intended device.

[Native snapshots, probe and byte checks](evidence/release-device-snapshot-review/device-snapshot-review.tar.xz) · [Manifest](evidence/release-device-snapshot-review/manifest.json)

The reviewer reproduced the decisions for 280 archived block cuts,
two lost-ack creation checks and four noncommitting observations.
Eight controls were rejected, including a lost acknowledged event,
a changed full head with the same state and an extra event on retry.
The archived block-cut probes supplied the original byte comparisons.
[Receipt examples and regression replay](evidence/release-device-receipt-audit/device-receipt-audit.tar.xz) · [Artifact manifest](evidence/release-device-receipt-audit/device-receipt-audit.json)

## Snapshot recovery on the selected candidate

The native probe linked the selected source `3c5e126609f2c3785505667619fb3a4cffbfa5df` and
repeated the six guest snapshot cases for wire 0.7 and 0.8. An absent
operation published no event. A support-only restore published its exact
event once. An accepted restore returned the original reply and preserved
the Journal. The probe compared the recovered histories and replies with
an independently computed in-memory reference.

The read-only receipt and snapshot reviewers agreed for each case.
The 136 archived snapshot members reproduced the earlier fixtures,
with the new source identity recorded in the corresponding metadata.
All eight reviewer controls were refused. The intended deployment
device still requires physical interruption qualification.

[Selected snapshot archive](evidence/release-selected-device-snapshots/selected-device-snapshots.tar.xz) · [Receipt](evidence/release-selected-device-snapshots/report.json)

## Interruption recovery on the selected candidate

The selected release libraries passed 102 recorded block-write prefixes
on disposable guest ext4 images. Each of three workloads started with
256 objects and an eight-event history. The tests covered one action
and the same schema migration in the legacy and v2 Journal formats.
Every workload reproduced 16 absent operations, 16 support-only
recoveries with one exact publication on retry, and two accepted
recoveries with the original reply and no new publication.

A separate InMemory execution supplied the expected history, transition
and original response. Fresh processes checked those results and the
original nine Journal files. An offline verifier separately rebuilt
each prefix from the recorded block writes, replayed the ext4 journal
and reconciled the files with all 102 native receipts. Each recorded
accepted event had its original recovery support.

The selected libraries also passed two 14-scenario kernel ENOSPC runs
in private bounded tmpfs mounts. Each run included five partial staging
writes. After space became available, retries and fresh-process
recovery reproduced the exact original bytes and Journal inventory.
The syscall verifier reproduced the results from both runs.

These results cover the recorded guest write order and the defined
disk-full cases. The intended deployment device's physical interruption
procedure and the whole P5 relation remain open.

[Inputs, traces and verifiers](evidence/release-selected-journal-interruption/journal-interruption.tar.xz) · [Artifact manifest](evidence/release-selected-journal-interruption/manifest.json)

## Guest interruption recovery on the exact v0.17.0 preview

Recovery probes linked against v0.17.0 at
`57a6f053087b26e554daf79c4617479dbc2022bc` reopened all 102 archived
ext4 write prefixes. A fresh InMemory reference reproduced the original
event, response and history for each workload. The archived
write prefixes were applied to disposable image files. After ext4
journal replay, the preview reopened each extracted Journal in a
fresh process and matched every original recovery receipt.

| Recorded operation | No publication | Support alone, exact retry | Accepted, exact reply |
| --- | ---: | ---: | ---: |
| Action | 16 | 16 | 2 |
| Legacy migration | 16 | 16 | 2 |
| v2 migration | 16 | 16 | 2 |

The preview also completed two live kernel ENOSPC runs using private
4 MiB tmpfs mounts. Each run exercised 14 scenarios, including five
partial staging writes and three delivery failures. Retries and fresh
process recovery matched the original Journal inventories and replies.

These checks cover the archived guest write order and the defined
storage-full cases. The intended deployment device's physical
interruption test and the whole P5 source relation remain open.

[Versioned interruption evidence](evidence/release-integration-preview-journal-interruption/manifest.json)

## Restored Journal inventory on the exact v0.17.0 preview

The recovery harness was rebuilt against the preview's deployment
libraries and replayed all 512 restored Journal inventories twice.
Every receipt and original persisted file matched the archived
expectations across wire versions 0.7 and 0.8. Each run confirmed 352
gap refusals, 28 refusals of retained operations without genesis, 32
refusals of an older head with the same state and six exact retries
that appended once.

The two compiled host opening paths matched the archived compiler
output after checkout paths were normalized. The packaged Linux musl
capture separately passed all 22 selected guard checks, and reversing
the gap decision failed the check. Lean rechecked six scoped inventory
theorems. Whole-source P5 and physical device qualification remain open.

[Inventory replay and correspondence evidence](evidence/release-integration-preview-journal-inventory/manifest.json)

## Fresh Store publication on the exact v0.17.0 preview

The compiled Store path reaches its single backend publication call
after matching the expected and current parent, constructing the
event and checking the candidate child. V2 also requires the exact
historical parent. A backend error cannot install carried child
validity. When the backend reports that the head moved, Store rereads
the head and returns a conflict. After an applied result, Store carries
the checked child before preparing the fresh receipt.

Both native adapters forward the same atomic argument product into
the shared repository check. The Journal takes its writer lock and
refreshes before dispatch. The memory path requires successful
validation and a successful publication callback before appending
the record and installing the head. A stale parent returns without
calling the publisher. A callback error preserves the current memory
head and record inventory. The Journal's durable state still depends
on where an I/O failure occurred and on the documented device
premises.

The compiler projection binds twelve bodies and constants to the
packaged preview. A fresh Lean kernel checked 26 control-flow
properties. Eight native checks passed, including a successful
publication, a stale parent, inconsistent atomic arguments on the
reference and Journal backends, and failed compare-and-set, failed
write and lost-acknowledgement schedules. Whole P3–P5 correspondence
and physical device qualification remain open.

[Fresh-publication certificate and native receipts](evidence/release-integration-preview-fresh-publication/manifest.json)

## Serialized Journal publication on the exact v0.17.0 preview

Ten process races used the archived Journal harness and the preview's
deployment libraries. Both workers prepared against the same parent.
Each race published one successor. A new process recovered the
original reply and preserved both command occurrences in each case.
The complete Journal inventories matched before and after restart.

Each visible successor had one successful rename in its trace.
The publishing process completed the staging file and directory syncs
around that rename while holding the exclusive writer lock. The
reopening process completed the original event's file and directory
syncs under its writer lock and issued no new successor rename.
These observations use diagnostic ext4 volumes.

The packaged compiler capture binds the lock, refresh, reader and
writer order. Lean checked 23 control-flow properties and six serial
repository laws. Under exclusive access and exact refresh, a visible
first publication makes a second attempt from the same parent stale.
This includes an earlier attempt with an uncertain acknowledgement.
The first visible successor remains authoritative through the second
attempt under the repository premises. Physical device qualification
and full P5 correspondence remain open.

[Serialized publication proof and process traces](evidence/release-integration-preview-serialized-publication/manifest.json)

## Resident Journal refresh after an uncertain predecessor

The v0.17.0 Linux musl executable rebuilt byte for byte. The two
predecessor interruption scenarios reproduced the complete archived
receipts with probes linked to that build. The first event was an
action in one scenario and a schema migration in the other.

A new probe kept the second reader open at the original genesis.
It failed either the predecessor file sync or the directory sync
during refresh, while the first writer held an uncertain result.
All four action and migration schedules preserved the Journal
files through the failed read. The same reader retried, reread
genesis, completed both predecessor barriers and appended the
following event. The final Journals matched the uninterrupted
comparisons. Fresh processes recovered both original responses.

The packaged compiler capture connects the refresh error to cache
replacement before the normal return. The Lean checks relate that
path to reconstruction of a sealed prefix, including explicit file
and directory barrier obligations for every newly read entry. A
fresh kernel checked 19 new claims and replayed the four archived
predecessor durability claims. Physical persistence still depends
on the declared filesystem and device premises. Full P5
correspondence and intended-device qualification remain open.

[Resident refresh and predecessor barrier evidence](evidence/release-integration-preview-resident-barrier/manifest.json)

## Historical field queries on the exact v0.17.0 preview

The packaged Store compiler capture connects field lookup to the
encoded scalar bucket, the historical interval and the entity's
existence at the queried position. The compiled writer opens the
new interval at the published position and closes the old interval
at that same position. An unchanged field preserves its interval.
A failed publication callback cannot update either index or install
the proposed head.

The Lean model compares the index with a direct calculation over
the complete field history. Under the scalar encoding, exact locator
and refresh premises, a warm reader has the same answers as a rebuild
from the sealed prefix. Appending a change preserves queries at
earlier positions. A failed refresh returns no index and a later
successful cold refresh must complete both original barriers.

Both Journal formats repeated an eight-event history containing a
scalar change and reversion, row creation and removal, a migration
that added a field, and a migration that dropped it. Independent
expected snapshots agreed with InMemory, the writer and the resident
reader on 10,260 field and reverse-reference queries. Fresh processes
matched another 2,052 queries and preserved the full Journal
inventories. Both repeats had identical receipts and files.

A fresh Lean kernel checked 20 compiled control-flow statements and
16 model statements. The checks rejected a changed publication path,
an inclusive closing interval, an incorrect proof, and a retained
value after a schema removed its field. Complete native P5 and
deployment-device qualification remain open.

[Historical field queries, compiler projection and proofs](evidence/release-integration-preview-field-history/manifest.json)

## Shared field-index buckets on the exact v0.17.0 preview

Rows with the same encoded value share an index bucket for their
entity type and field. The compiled updater stores the encoded
value and the offset of the row's open interval. Creation starts
with empty maps. Appending saves the position of the appended
entry. Closing updates the saved entry in the matching bucket
and removes only the original row's locator.

The locator model proves that every saved offset identifies its
row's open interval and that every open interval has exactly that
locator. Updates to one row preserve the other rows in its bucket,
including when a value changes and later returns. For any ordered
sequence of projected field updates, querying the interval index
equals directly applying all updates through the requested
position. This argument uses the ordinary map and vector
semantics, complete scalar projections and the accepted
repository's ordered updates.

Both Journal formats repeated a sixteen-event history with rows
moving into and out of shared buckets, creation, retirement, and
two migrations. The independent expected snapshots matched the
resident field and reference answers in 39,780 comparisons.
Fresh processes matched another 4,420 comparisons and preserved
the complete saved Journal inventories. The repeats produced the
same receipts and files.

The fresh kernel rechecked 19 theorem roots. The controls rejected
using a neighboring compiled offset, replacing the index during
equivalent creation, saving an incorrect model locator, supplying
an invalid proof, and losing a neighboring row in a verified
receipt. Whole-source P5 and physical-device qualification remain open.

[Shared-bucket evidence and verifier](evidence/release-integration-preview-field-locators/manifest.json)

## Historical reference intervals on the exact v0.17.0 preview

Core stores intervals in the target row's incoming-reference bucket.
An add appends an open interval. A removal closes the first still-open
interval for the exact source row and field. A historical read includes
the add position and excludes the removal position.

The model derives the unique open interval from an initially empty
index and legal insertions and removals. Each exact, complete delta
advances the modeled relation to the intended next relation. For any
ordered accepted history, the index answers every position with the
same edge multiplicities as directly applying the edits through that
position. Changes leave every unrelated target bucket unchanged.
The source checks cover the compiled update and read paths and
Journal forwarding. The argument uses the ordinary collection
operations and the accepted stream's complete deltas and ordering.

Two executions of each recorded fixture linked the unchanged harness
to the exact preview libraries. Both Journal profiles matched every
archived output and file byte. Fresh processes preserved the Journal
inventories. Data, behavior and index replay each matched all
78 selected intervals per profile, for 468 replay reports. A fresh
Lean kernel rechecked nine theorem roots. The controls rejected an
inclusive removal boundary and an invalid proof.

[Evidence and reproduction manifest](evidence/release-integration-preview-reference-intervals/manifest.json)

## Capture recovery on the intended device

Use the current [device capture kit](evidence/release-read-recovery-device-review/device-capture-kit.tar.xz) with the read-recovery
preview `955b86227d2c04a648a508381511807786dc9631`. Its
[review procedure](evidence/release-read-recovery-device-review/DEVICE-REVIEW.md) keeps the reference and recovery evidence
on a separate filesystem and uses the deployment profile captured before
qualification. The two static native probes from the prior kit retain
their original bytes. The collector saves the Journal before and after
native recovery, with the observed head and reply bytes.

The physical review requires native evidence for every listed case and
checks creation, action, legacy migration and v2 migration separately.
The original review could report complete operation kinds when one
migration profile was missing. The revised review rejects that input
and also rejects a missing per-case native receipt even when the four
fixtures are covered elsewhere in the campaign.

All eleven native quiesced-snapshot rehearsals reproduced the original
results after extracting the revised kit. Each coverage control
reproduced its missing check before the corresponding repair.
Physical interruption qualification on the intended device remains open.
[Verification](evidence/release-read-recovery-device-review/verification.json) · [Prior device rehearsal](evidence/release-legacy-read-recovery/device-rehearsal.json)

## Strict JSON reader compatibility on the exact v0.17.0 preview

Core can reuse an owned JSON value when its shape and number
representations satisfy the conservative strict reader check. The
compiled check permits at most 64 total enclosing containers.
The locked serde_json reader permits a nesting depth of 127.
Values outside the reuse check take the original text reader path
and retain its result or error.

Store checks the event payload with one enclosing object and the
surrounding envelope with zero. The model establishes exact reader
reconstruction after inserting the retained payload beneath the
original field name. The proof preserves every other field and the
full key sequence. The source checks also cover the strict reader
call and typed equality check for retained operation records. The
native argument relies on the primitive lexical round trips, exact
representation of JSON values and collection operations.

The native probe linked the exact package libraries, checked
121,203 shape and enclosing-depth combinations, and round-tripped
all 44,655 eligible embedded values. It matched the reader results
and errors at the fallback and parser boundaries, including the
depth boundary at 127 and 128, empty containers, repeated keys
and integer limits. A fresh Lean kernel rechecked 12 statements.
The controls rejected changed depth and duplicate-key branches and
an invalid proof. The remaining typed codec and whole-source
relations in P5 and P6 remain open.

[Reproduction evidence and manifest](evidence/release-integration-preview-strict-codec/manifest.json)

## Historical row reads on the exact v0.17.0 preview

At a fixed history position, the Store's raw read selects the newest
version at or before that position. A removal excludes the key from
the live inventory beginning at the removal position. The removed
row's versions remain readable by revision for replay. A previously
used identity retains its original lifetime.

The model equates the reverse version search with a forward replay
scan. It proves that later appends and removals preserve earlier
answers, that a selected version has a maximal eligible position in a
chronological history, and that live enumeration agrees with the
replayed view. Journal refresh supplies updated versions before creations
and retains the first removal. The compiled projection covers the
readers, cache mutation and refresh calls.

The native checks compared 7,616 complete temporal row products from
17 prefixes in each of two wire profiles, including two schema changes.
They checked exact revisions, typed key order and removal positions
in the in-memory Store, the Journal writer, a separate resident reader
and a fresh process. Fresh reopen preserved the file inventory.
Thirteen statements passed a fresh Lean kernel check. The controls
rejected a wrong removal observation, four changed compiler fragments
and an invalid proof.

The model assumes canonical Store-produced event batches, chronological
version insertion and the native map and iterator representation laws.
The full native producer, persistence and replay composition remain
open under P5 and P7.

[Reproduction archive](evidence/release-integration-preview-row-history/preview-row-history.tar.xz) · [Artifact manifest](evidence/release-integration-preview-row-history/manifest.json)

## Encoded size limit on the corrected release

The corrected resident host build and Linux musl release build
produced identical receipts for twelve cases each on guest ext4.
The Journal limit is 33,554,432 encoded bytes. The writers
produced the following results on legitimate Store and Session
operations with multibyte and escaped characters in the input.

| Entry | Accepted size | Refused size | Original result after refusal |
| --- | ---: | ---: | --- |
| Store creation | 33,554,431 | 33,554,433 | Genesis remained absent and a smaller creation succeeded. |
| Store transition | 33,554,428 | 33,554,434 | Resident and fresh Stores retained the same parent and a smaller transition appended once. |
| Noncommitting Session support | 33,554,432 | 33,554,434 | The support file remained absent and a freshly established Session saved a smaller response under the same ID. |

Accepted creation and transition files matched the complete
in-memory Store products byte for byte. The Session accepted
support at the exact limit and redelivered all 33,552,172 original
response bytes from a fresh process without appending an event.
The smaller retry also recovered and delivered its complete response.

Six cold-reader cases tested creation and transition documents at
one byte below, at and one byte above the limit. The admissible
sizes reconstructed the same history and exact data and behavior
replay receipts. The above-limit reads refused at the documented
size check. Reading left the publication bytes intact.

The results cover the byte limit, failure recovery and process
restart under the observed guest filesystem. Whole P5
correspondence and interruption qualification on the intended
device remain open. [Reproduction archive](evidence/release-corrected-journal-byte-limit/journal-byte-limit.tar.xz) · [Manifest](evidence/release-corrected-journal-byte-limit/manifest.json)

## Release decision

The in-memory and Store creation checks now cover exact installation and
equivalent retry. [Original Store creation and recovery](release-store-creation.md)

The source correspondence still needs the retained-record producer, the
schema-chain and seed validation bodies, the named history, codec and
projection refinements, and the complete P1–P8 argument.
Process-interruption evidence comes from the test guest. Filesystem and storage
survival must be qualified under the intended deployment interruption model.
[Production release decision](release-candidate.md)

## One recovery ID across different operation kinds

The corrected release runs three pairs of competing public Session
operations from the same exact v2 origin. The pairs combine a committing
action, a noncommitting refusal and a schema migration. Both workers
prepare their original responses before trying to retain the same
operation ID. Each pair runs in both prescribed orders and in four
schedules where both workers are released before either result is read.

Across 18 trials, one worker retained its original support and the
other received a backend refusal. A committing winner published one
event. A refusal winner retained its observation at the original head.
A fresh process delivered the winning response exactly, checked data and
behavior replay and preserved the complete Journal inventory. Both
original responses matched ordinary InMemory execution. Each final
Journal matched the uncontended Journal for its winning operation.

The frozen Store compiler capture checks that both typed support
writers use the same filename under the Journal writer lock. Read
errors refuse the attempt, an equal original can be retried, and the
absent case alone calls the document writer. Five changed control
routes were rejected. A fresh Lean kernel checked four serial-slot
laws, including preservation of an occupied slot and exactly one
installation for two distinct contenders in either order. The model
applies after lock serialization and exact typed file decoding.
Physical durability and whole P5 remain release obligations.

[Reproduction archive](evidence/release-shared-recovery-id/shared-recovery-id.tar.xz) · [Artifact manifest](evidence/release-shared-recovery-id/shared-recovery-id.json)

## Completing a retained support barrier on retry

If the directory sync fails after a support rename, the operation file
can already be visible. The same Session can retry the operation ID.
The Journal reads the retained record and completes its file and
directory syncs before accepting it.

A native check of the corrected release exercised an action, a refused
invocation and a migration on guest ext4. Each route ran without a fault
and with three schedules. The schedules failed the directory sync
after the support rename, followed in two cases by another failure in
the retry's file or directory sync. Across twelve runs, all fifteen
injected errors left the Session quarantined, with the original support
bytes present and no terminal event. Each errored attempt refused a
replacement ID. The original ID succeeded once the barrier completed.
Each action and migration published exactly one event. The refused
invocation published zero events. A fresh process in every run recovered
the exact original response, passed data and behavior replay and
preserved all Journal bytes. The event, head and full file inventory
matched the corresponding no-fault run.

This exercises Linux syscall error handling on the guest filesystem.
The actual deployment mount still requires interruption qualification.
[Reproduction archive](evidence/release-support-retry-barriers/support-retry-barriers.tar.xz) · [Artifact manifest](evidence/release-support-retry-barriers/support-retry-barriers.json)

## Completing the predecessor barrier before the next write

The frozen release exercised an action and a migration as the first
event in separate Journals. Each event's directory sync returned an
error after its rename. The resident writer remained quarantined
and its first event already appeared in the directory. Separate
opening attempts by the next writer failed the predecessor file
sync and the predecessor directory sync. Neither failed attempt
changed the Journal or accepted a following operation.

A later open completed both barriers under the writer lock and the
new process appended an action from the exact predecessor. The
first resident Session retried with the original operation and
returned the exact accepted result without continuing at its older
head. A new process then replayed the two-event prefix and delivered
both original replies. The complete Journals matched the equivalent
uninterrupted comparisons byte for byte.

Four Lean theorems extend the prior cut model. Before any accepted
successor, a successful reader must complete the original event's
barriers. If the successor survives a cut, the predecessor and both
recovery support records survive under the stated filesystem
premises. The native trace checks the gate against actual syscall
results. The fresh kernel rejected an omitted reader directory gate
and a substituted theorem proof. Complete reader/storage refinement
and the actual deployment device remain release obligations.
[Reproduction archive](evidence/release-uncertain-event-successor/uncertain-event-successor.tar.xz) · [Artifact manifest](evidence/release-uncertain-event-successor/uncertain-event-successor.json)

## Restored Journal inventory and the expected endpoint

The optimized compiler capture for `02936f349569b0e466331d2ed6f23a57bb824734`
binds the final inventory guards of `JournalBackend::open`. The guards
reject support without genesis, require the ordered positions to equal
a contiguous range from zero, and compare its length with the checked
successor of the reconstructed head position. A reversed gap branch
failed the compiled-path checker.

A fresh Lean kernel checked six properties of those final guards. They
cover the orphan and gap refusals, agreement between a successful guard
and the complete positions of a present head, the no-genesis condition
for a missing head, and refusal of overflow at the maximum position.
The proof takes the scanned ordered positions and reconstructed head as
inputs, corresponding to the named BTreeSet, checked read and refresh
boundaries. It rejected replacing a theorem term and dropping the bound.

The optimized release libraries opened or refused 512
private restored directories per run across profiles 0.7 and 0.8. Each
case selected from the exact genesis, three original transitions and
three original support files, with and without abandoned staging.
The checker observed 352 gap refusals and
28 support-without-genesis refusals per run.
In 32 cases, a valid earlier
prefix had the same state as the expected latest head. Journal opened
the earlier prefix and Session refused establishment against the later
head. An absent operation support file refused recovery for that ID.
An exact retained operation at its original current parent permitted
retry. The 6 executed retries reproduced the
original response, the exact next event and the expected head. All
other restore and recovery checks preserved the supplied bytes, including
the staging file. The two runs retained identical reports and originals.

After extraction, run `python3 -B verify.py .` to repeat the report and
compiled guard checks. Run `python3 -B check_kernel.py --lean /path/to/lean`
for fresh proof checking with Lean 4.30.0. The evidence covers the inventory
guard and its observed composition with action recovery on guest ext4.
Full P5 source correspondence and deployment-device qualification remain open.

[Compiler excerpts, Lean checks and restore matrix](evidence/release-journal-inventory/journal-inventory.tar.xz) · [Manifest](evidence/release-journal-inventory/manifest.json)

## Journal compiler evidence on the corrected candidate

The current native compiler excerpts for event serialization, support
publication and the commit and migration constructors match the
previously checked bodies after removing source coordinates. Eight
distinct earlier Journal compiler captures name 25 workspace source
paths. Every named workspace file matches the corrected tree byte for
byte. Captured file contents were compared directly. Paths whose file
contents are absent from the capture are checked through the two
source trees and retain their named boundary obligations.

The existing publication, envelope, writer and support verifiers ran
again. The reopening and interruption proof verifiers replayed their
kernel statements against the retained compiler and model evidence.
The exercise binds the checked code to the candidate source. The
physical interruption and recovery checks on deployment storage, and
whole P5 correspondence across the advertised premises, remain open.
[Reproduction archive](evidence/release-frozen-store-correspondence/frozen-store-correspondence.tar.xz) · [Artifact manifest](evidence/release-frozen-store-correspondence/frozen-store-correspondence.json)

## Exact predecessor across Memory and Journal

The shared Memory and Journal commit check now requires that the new
state carries the same position as its transition record. The existing
checks bind the record to the exact predecessor and its successor position,
and bind the replacement head to the exact result. Journal refresh uses
the same check for each entry it appends to the cache.

The candidate is `3c5e126609f2c3785505667619fb3a4cffbfa5df`, tree `b22a1ce389bca34605a6e798ed94f186453a5ad5`, derived from the fixture-corrected source
`02936f349569b0e466331d2ed6f23a57bb824734` by a one-line Rust change. It passed all
13 canonical quality gates, including
1,798 workspace tests and
143 external consumer tests. All five
release steps passed across the recorded gate and package runs. The first
quality run reached the final script-test gate with an incorrect ripgrep
path. That entire gate passed after the tool path was corrected, and the
package run used the same exact source. The checked package reproduced the
433 frozen complete public CLI cases. A fresh Lean kernel checked
33 structural and control-flow statements. The
baseline projection could not discharge the result-position invariant, and the
fresh kernel rejected an invalid replacement theorem.

The structural relation starts at a valid position-zero creation. It
preserves the exact state reference carried by each predecessor through
successful appends and checked Journal refresh. The correspondence relies on
the specified production storage premises, Rust state-reference comparison
and immutable record ownership. P5 durability and P7 complete semantic replay
remain open, and deployment performance and interruption are still required.

[Checked package, source bundle and proof receipts](evidence/release-backend-predecessor/backend-predecessor-candidate.tar.xz) · [One-line source change](evidence/release-backend-predecessor/backend-predecessor.patch) · [Artifact manifest](evidence/release-backend-predecessor/manifest.json)

## Serialized publication on the read recovery preview

Seven compiled Journal bodies match the previously checked lock, refresh,
read and write bodies byte for byte. The current capture comes from the
compiler invocation that linked the exact published package. Lean rechecked
29 existing obligations and six new laws connecting recovery and writer
serialization. Under the stated persistence and reopening premises, a
surviving event retains its original content and support. A second writer
from the same old parent is stale after exact reopening. An absent event
leaves the old parent eligible for a complete retry.

Ten process races linked against the current candidate's deployment libraries
on guest ext4. Each published one successor. The ten original replies and
20 command occurrences survived restart with identical Journal files. Traces
confirm the writer and reopening barriers under the exclusive lock. This
binds the scoped proof and these native results to the shipped source.
Complete native P5 and P8 correspondence and physical interruption on the
intended device remain open. [Compiler, kernel and native evidence](evidence/release-read-recovery-journal-publication/journal-publication.tar.xz) · [Summary](evidence/release-read-recovery-journal-publication/summary.json)

## Storage exhaustion on the read-recovery preview

On both the host and Linux musl builds of commit
`955b86227d2c04a648a508381511807786dc9631`, the 14 archived kernel
ENOSPC cases reproduced the original replies, histories and Journal
inventories. Five cases per build completed a partial staging write
before the kernel refused the next write. Three cases per build
exercised failed delivery after the applicable publication.

Each build also passed seven new cases in a private tmpfs limited to
64 inodes, with data blocks available at the time of failure. Two
cases exercised initial writer-lock creation and genesis staging.
The other five exercised staging recovery support for actions,
noncommitting observations and migrations, and staging action and
migration events after support was already retained.

The kernel traces locate the error at the corresponding write or
file creation. An event-stage failure retained the exact earlier
support, and no event appeared before retry. After resources became
available, the same operation completed and a fresh process recovered
the exact original result without appending. The offline checks refused
an incorrect syscall error and an incorrect publication status.

This is kernel capacity and process recovery evidence on bounded test
filesystems. The intended ext4 device still requires its physical
interruption qualification, and complete native P5 and P8 remain open.

[Reproduction archive](evidence/release-read-recovery-space/storage-exhaustion.tar.xz) · [Verification summary](evidence/release-read-recovery-space/summary.json) · [Checksums](evidence/release-read-recovery-space/SHA256SUMS)

## Archived interruption recovery on the read-recovery preview

The host and Linux musl builds of commit
`955b86227d2c04a648a508381511807786dc9631` reproduced the expected recovery
on all 280 original ext4 images. The controller matched each entire image
to its archived digest before ext4 journal recovery. Each native build
then recovered from its own copy of the extracted Journal and matched the
original result and authoritative file bytes.

| Workload | Complete block prefixes | Incomplete-write images | Parent alone | Support alone | Accepted event |
| --- | ---: | ---: | ---: | ---: | ---: |
| Action | 34 | 0 | 16 | 16 | 2 |
| Legacy migration | 34 | 48 | 40 | 40 | 2 |
| V2 migration | 34 | 48 | 40 | 40 | 2 |
| Migration with approval | 34 | 48 | 40 | 40 | 2 |

Each support-only case retried once and reached the original result.
The accepted cases recovered the original response with no append.
The two builds also matched all 102 results from the separate archived
guest rehearsal. The offline receipt check refused an incorrect image
digest and a missing native result.

These results cover the recorded write sequences and the archived
incomplete-write selections. Physical interruption on the intended
device and full P5 and P8 correspondence remain open.

[Summary](evidence/release-read-recovery-block-cuts/summary.json) · [Separate guest rehearsal](evidence/release-read-recovery-block-cuts/separate-rehearsal.json) · [Reproduction archive](evidence/release-read-recovery-block-cuts/archived-recovery.tar.xz) · [Checksums](evidence/release-read-recovery-block-cuts/SHA256SUMS)
