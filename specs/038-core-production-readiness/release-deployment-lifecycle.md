# Portable Core lifecycle qualification

The deployment kit now runs the resident campaign and the four recovery lengths
from the same archive. The recovery command uses the recorded volume and CPU
placement, rechecks each resident workload against its frozen original products,
and starts a fresh process for each copied prefix. The release executable and
the accepted 65 ms p95 criterion are the same as in the resident campaign.
[Run instructions](evidence/release-candidate-qualification/qualification-kit.md)

## Guest result

The unpacked archive also passed all five resident workloads on the same guest
volume. Its highest p95 was 63.063 ms against the 65 ms limit. That run matched
all 3,721 original product bindings and all 16 lifecycle restarts. The earlier
resident campaign and its misses remain part of the release record.
[Resident qualification history](release-candidate.md#earlier-resident-performance-on-guest-cpu-0)

The exact candidate `42003d56d72d38ef83177634b52a956372626cd4` recovered the
original response bytes in all 16 cases and preserved every journal file name
and byte. Four controls confirmed that the checker refuses changed recovered products or outcomes. Times below measure a fresh process's native recovery on guest
ext4 with normal filesystem cache conditions.

| Objects | Initial events | After 1 (s) | After 8 (s) | After 32 (s) | After 128 (s) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 0.057 | 0.098 | 0.176 | 0.553 |
| 256 | 8 | 1.072 | 1.539 | 3.141 | 9.120 |
| 2 | 128 | 0.555 | 0.563 | 0.652 | 1.052 |
| 256 | 128 | 9.090 | 9.220 | 10.485 | 17.030 |

Session establishment and the cumulative first 1, 8, 32 and 128 operations
are recorded separately. With 256 objects and 128 initial events, establishment
took 7.956 seconds and the first 128 resident operations took 7.118 seconds
in total. At that prefix the journal held 73.5 MB of logical files and sampled
recovery high-water RSS reached 290 MiB. One 57 ms restart finished before the
runner obtained a memory sample.
[Guest receipts and offline audit](evidence/release-candidate-qualification/lifecycle-guest-evidence.tar.xz) · [Result and checksums](evidence/release-candidate-qualification/lifecycle-guest-result.json)

The intended deployment host still needs to pass the resident campaign and
qualify its storage under the declared interruption model. The fault scenarios
and whole-source correspondence remain governed by the release criteria.
[Release decision](release-candidate.md)

## Program and policy admission costs

Two serial guest runs each measured 43 cells, with eight recorded
warmups and 128 measured calls in each cell. The workload covers five
wire versions, a rejected derived dependency cycle, builder cases with
one and 128 entity declarations, accepted and rejected migrations, and
an archived execution and evidence policy pair.

The distributed CLI measures process launch, file reads, admission and
complete output capture. The resident harness links the exact optimized
musl libraries from the locked release build. It starts with the input
already in memory and measures the indicated public operation and its
returned product. Separate cells record predecoded wire admission,
report encoding, builder completion, and migration with preadmitted
modules. The policy cell parses the two original policy documents,
checks their recorded link and emits their complete canonical documents.

Every sample checked the complete product and exit code against the
previously published CLI or the archived policy documents. Each run
preserved all 5,848 comparisons, including warmups, and every raw
timing. Both ran on guest CPU 4. Values are diagnostic nearest-rank
p95 in milliseconds. Each cell has its own independent samples.

| Operation | Run 1 p95 (ms) | Run 2 p95 (ms) |
| --- | ---: | ---: |
| 0.6 module via the packaged CLI | 5.864 | 6.035 |
| 0.6 module from JSON, resident | 5.995 | 6.066 |
| 0.6 module from decoded wire, resident | 1.798 | 1.807 |
| 0.6 admission report encoding only | 0.059 | 0.055 |
| 0.8 module from JSON, resident | 0.464 | 0.480 |
| 128 declarations, builder construction and finish | 2.429 | 2.426 |
| Migration including both module admissions | 3.296 | 3.323 |
| Migration with both modules already admitted | 1.204 | 1.194 |
| Archived execution and evidence policy pair | 0.282 | 0.280 |

The largest measured p95 across either run was 6.066 ms. These
intervals describe admission and encoding. The 65 ms release gate
applies to the full resident durable transition. The deployment host,
standalone read-document admission, remaining admission combinations,
and other lifecycle cost categories retain their existing qualification
requirements.

The archive contains the frozen workload, original outputs, raw
per-call timings, compile receipt and resident worker. The verifier
recomputes all quantiles from the raw rows and checks the exact
frozen release candidate and inputs. It can be run with Python 3.
To repeat the timed campaign, use the candidate CLI with its original
checksum and the worker in the archive. Choose a CPU available on the
measurement host.

```bash
python3 -B verify-admission-costs.py admission-costs.tar.xz admission-costs.json
tar -xJf admission-costs.tar.xz
python3 -B campaign.py measure frozen rerun --cli /path/to/behavior --worker ./admission_worker --cpu 4
```

[Reproduction archive](evidence/release-admission-costs/admission-costs.tar.xz) ·
[Manifest](evidence/release-admission-costs/admission-costs.json) ·
[Verifier](evidence/release-admission-costs/verify-admission-costs.py)

## Cost of the original observations and identity checks

The diagnostic harness links the exact Core and Store libraries used
by the frozen endpoint. It adds timers to the experiment and calls the
existing identity checks after the ordinary audit. The product path and
public result contracts use the same release source. The smoke case
and all five measured trials matched the original product bindings.
Across those trials, all 682 complete observations and 3,721 archived
product bindings matched. Each of the six fresh-process restarts
returned the original response without appending another record.

Each measured trial uses eight preserved warmups and 128 samples on the
ext4 guest. The table shows nearest-rank p95s in milliseconds. There is
a repeat of the 256-entity, eight-event case. These are individual
elapsed intervals. The transition-record identity check includes its
existing bundle validation, so the two identity rows overlap in work.

| Interval | 2 entities, 8 events | 256 entities, 8 events | 2 entities, 128 events | 256 entities, 128 events | 256 entities, 8 events repeat |
| --- | ---: | ---: | ---: | ---: | ---: |
| Copy of actual commit arguments | 0.033 | 0.529 | 0.029 | 0.456 | 0.498 |
| Historical head read and check | 10.135 | 30.173 | 3.868 | 24.587 | 25.684 |
| Original Safety validation | 1.882 | 56.581 | 1.559 | 47.781 | 51.995 |
| Full post-state export | 0.433 | 30.530 | 0.377 | 25.529 | 28.345 |
| Encoding the eight-value observation | 0.120 | 2.047 | 0.095 | 1.766 | 1.844 |
| Compressing and saving the observation | 101.123 | 155.151 | 67.593 | 68.119 | 71.094 |
| Separate bundle identity check | 0.567 | 9.207 | 0.474 | 7.753 | 8.161 |
| Separate transition-record identity check | 0.386 | 9.785 | 0.305 | 9.153 | 9.629 |
| Separate state verification after version reads | 0.192 | 9.604 | 0.170 | 8.159 | 8.882 |

The commit argument copy is a cost of the observation harness inside
the product interval. The historical head read, Safety validation,
export, complete encoding, comparisons and evidence retention are
outside the product interval. Evidence retention includes launching
the compression helper, writing the file and syncing the file and
directory. The separate identity checks use the actual captured action
bundle and record, and verify a separately read state through the
existing snapshot API. They measure independent checks of those
objects outside the measured transition and audit.

The archive preserves the separate timers and every recorded warmup.
It includes both harness sources, the original and observed digest
manifests, the exact reply and history comparison receipts, and the
restart receipts. The verifier recomputes the phase quantiles. The
full Journal and observation files remain in the owned run directory,
and can also be supplied to the offline verifier.

The instrumented product p95 ranged from 24.32 to 176.54 ms across the five measured trials. The 65 ms release gate uses the frozen uninstrumented endpoint and intended host.

A later diagnostic measures identity work inside the actual Session
commit. [Publication timings](#identity-work-inside-publication)

[Reproduction archive](evidence/release-observation-costs/observation-costs.tar.xz) ·
[Manifest](evidence/release-observation-costs/observation-costs.json) ·
[Verifier](evidence/release-observation-costs/verify-observation-costs.py)

## Combined publication and delivery failures

Two separate writer processes prepare from the same expected parent.
One case returns a storage error before Journal publication. The
other returns a storage error after the real Journal has applied the
event. In both cases the affected Session sees an uncertain outcome.
A later independent writer then advances the Journal before the
original Session retries.

The retry recovered the already committed event when acknowledgment
was lost. Its older history carried no authority to continue from the
new head. When the first writer failed before publication, the writer
prepared at the same parent successfully committed instead. The retry
and fresh-process recovery refused the first writer's unaccepted
operation.

Each fresh verifier used the independently expected origin and latest
head. It recovered the earlier accepted response, performed a partial
write and a final flush failure, and delivered the complete original
bytes to a new sink. It also checked that the latest accepted result
could continue, verified the whole data and behavior prefix, and
compared the exact command stream against the ordinary InMemory
reference. The Journal had identical file bytes before and after each
fresh-process recovery. Failed sinks retained the exact written bytes
and each retry used its own sink.

The matrix places the fault at operations 1, 8, 32 and 128 with two
entities, and at operation 8 with 256 entities. Each cell has one
deterministically ordered fault schedule. The later writer adds one
event after the selected operation. Across the ten cells there were
364 verified events, 728 exact command occurrences and 20 performed
delivery failures. Both command occurrences for every event survived,
with their original common intent and distinct occurrence identities.

The cells record individual elapsed intervals in milliseconds. Fresh
recovery includes loading the saved response and establishing the
current prefix. The preceding 344 contiguous transitions also retain
a combined prepare, commit and durable reply interval for each call. These
are observed schedule timings. The production 65 ms p95 gate still
uses its frozen resident workload.

| Uncertain outcome | Entities | Operation | Faulted commit | Original retry | Fresh recovery | Complete delivery retry |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Before publication | 2 | 1 | 16.45 | 4.99 | 21.52 | 3.80 |
| Lost acknowledgment | 2 | 1 | 22.58 | 7.78 | 21.59 | 3.56 |
| Before publication | 2 | 8 | 14.24 | 5.37 | 74.93 | 3.44 |
| Lost acknowledgment | 2 | 8 | 20.48 | 6.41 | 72.47 | 3.66 |
| Before publication | 2 | 32 | 13.55 | 5.11 | 187.37 | 3.62 |
| Lost acknowledgment | 2 | 32 | 18.82 | 6.03 | 188.12 | 3.84 |
| Before publication | 2 | 128 | 13.65 | 4.63 | 969.35 | 4.33 |
| Lost acknowledgment | 2 | 128 | 18.68 | 6.42 | 984.20 | 3.87 |
| Before publication | 256 | 8 | 20.84 | 20.42 | 663.32 | 4.34 |
| Lost acknowledgment | 256 | 8 | 27.12 | 37.49 | 664.82 | 3.92 |

The injection is in the host adapter around the unchanged Journal.
The artifact contains the complete Journal, retained support, delivered
bytes and process receipts. A first harness attempt was refused
because its newly created Journal directory exposed group permissions.
The corrected harness creates a private directory. Physical
interruption qualification on the deployment device remains open.

[Reproduction archive](evidence/release-combined-lifecycle/combined-lifecycle.tar.xz) ·
[Manifest](evidence/release-combined-lifecycle/combined-lifecycle.json) ·
[Verifier](evidence/release-combined-lifecycle/verify-combined-lifecycle.py)

## Identity work inside publication

The diagnostic build starts from the frozen source and adds exclusive
elapsed timers inside `Session::commit_with_recovery`. Its publication
path retains the existing preparation, validation, canonical encodings,
identity computations, Journal writes and syncs. The instrumentation
patch and build receipt identify the separate binary used for the
measurement. The frozen qualification endpoint retains its own build
identity and 65 ms release gate.

Each measured trial retains eight warmups and 128 samples. The smoke
case and five measured trials matched all 3,721 archived product
bindings. All 682 complete observations matched the independent
ordinary InMemory execution. Each of the six fresh-process restarts
returned the exact original response without publishing another event.

The table reports nearest-rank p95 in milliseconds from the ext4
guest. Identity work includes retained history checks, candidate and
bundle identity, entity content identity, state accumulator updates,
state identity and new event identity. The individual identity
intervals shown are included in that row. The two filesystem rows
separately capture support and event writes, file sync, rename and
directory sync. Each grouped value is summed per sample before its
quantile is calculated.

| Interval | 2 entities, 8 events | 256 entities, 8 events | 2 entities, 128 events | 256 entities, 128 events | 256 entities, 8 events repeat |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Identity work inside commit | 3.894 | 9.822 | 3.937 | 9.495 | 9.483 |
| State identity | 1.843 | 1.834 | 1.853 | 1.979 | 1.823 |
| State accumulator updates | 1.829 | 1.833 | 1.845 | 1.845 | 1.858 |
| Commit bundle identity | 0.095 | 2.601 | 0.101 | 2.552 | 2.532 |
| Canonical encoding of the new event | 0.020 | 0.457 | 0.028 | 0.440 | 0.439 |
| Recovery support write, rename and sync | 6.778 | 8.840 | 17.928 | 7.654 | 7.479 |
| Transition write, rename and sync | 6.551 | 8.271 | 16.843 | 7.094 | 6.899 |
| Complete Session commit with recovery | 18.568 | 44.038 | 34.115 | 42.613 | 40.660 |

The raw samples retain invocation counts and elapsed nanoseconds for
each interval, along with unassigned commit time. The verifier checks
the actual route, including one support and one event publication per
operation and use of the retained canonical record for the Journal
envelope. It rejects missing support sync, a changed encoding route
and overlapping elapsed intervals. These elapsed measurements include
the cost of instrumentation and the existing diagnostic capture. The
intended host still supplies the production latency and physical
interruption evidence.

[Reproduction archive](evidence/release-publication-costs/publication-costs.tar.xz) ·
[Manifest](evidence/release-publication-costs/publication-costs.json) ·
[Verifier](evidence/release-publication-costs/verify-publication-costs.py)

## Standalone read admission costs

A native worker linked to the optimized Core library from the locked
Nix release measured standalone read admission with all five supported
module wire profiles. The standalone document uses its own 0.7
format. The corpus includes scalar and query projections, modules with
1 and 128 entity declarations, read names shared with a declared
read, and both wire and semantic refusals. It checks where a valid
admitted read produces a runtime overflow or rejects its arguments
or state. The earlier and frozen packaged CLIs matched each other
byte for byte on all 34 original requests.

The worker timed the applicable routes separately. It compared each
result after the timed interval, using the admitted read to reproduce
the original complete record or the returned complete admission
report. Ad-hoc results retained their undeclared status. The worker
checked the number of declared reads and module identity before and
after each cell. The request route includes execution and construction
of its result record. Serializing the result for comparison and
process startup are outside the timed interval.

The pinned guest completed two serial runs of 209 cells, one in each
order. Each cell has eight recorded warmups and 128 measured calls.
All 56,848 warmup and measured products matched. The table gives the
lowest and highest individual cell p95 values in milliseconds across
the two runs. The routes have different applicable cases, and the
ranges describe this diagnostic workload.

| Route | Lowest cell p95 | Highest cell p95 |
| --- | ---: | ---: |
| Standalone document decoding | 0.019 | 0.861 |
| Read admission against a retained module | 0.003 | 2.692 |
| Fresh module and standalone read admission | 0.075 | 10.790 |
| Predecoded read via a new Builder | 0.006 | 1.588 |
| Predecoded read via a retained Builder | 0.004 | 1.383 |
| Execution of an already admitted read | 0.107 | 2.889 |
| Request decoding, standalone admission and execution | 0.021 | 6.751 |

The archive includes the prospective input and outcome plan, the
frozen earlier products, the locked library and worker receipts,
and all timing samples. The verifier regenerates the cases and
rejects changed expected products, missing samples and changed
quantiles. The remaining program and policy admission combinations
are tracked separately from this completed standalone read workload.

[Reproduction archive](evidence/release-read-admission/read-admission.tar.xz) ·
[Manifest](evidence/release-read-admission/read-admission.json) ·
[Verifier](evidence/release-read-admission/verify-read-admission.py)

## Program and policy preparation costs

The native worker links the optimized libraries from the locked Nix
release. The corpus crosses five module wire profiles and two
declaration counts with five policy configurations, including legacy,
trusted and explicit migration rules. Each of the 50 program-policy
pairings checks the complete prepared genesis document against its
input policy and seed and the declaration identities from the earlier
CLI's full admission report. The earlier and frozen packaged CLIs
matched byte for byte on all eleven program admission reports.

The policy-only cases check original archived policy documents and
their configured associations, typed bound and unbound context,
legacy and strict verification profiles, and exact validation
diagnostics. The archived action and migration fixtures share one
origin. Two fresh in-memory initialization calls reproduced that
genesis, position-zero head and history exactly.

Two serial guest runs of 264 cells measured 128 calls per cell after
eight recorded warmups. All 71,808 products, including warmups,
matched the frozen expectations. The table shows the lowest and
highest cell p95 values in milliseconds. The fresh preparation route
includes module admission and policy parsing. The retained route
starts with both objects already admitted. The archive separately
records strict JSON decoding for applicable case inputs and encoding
of the admitted products.

| Route | Lowest cell p95 | Highest cell p95 |
| --- | ---: | ---: |
| Fresh program admission | 0.089 | 8.191 |
| Execution policy admission | 0.059 | 0.117 |
| Evidence policy admission | 0.026 | 0.103 |
| Execution policy and typed context admission | 0.020 | 0.162 |
| Typed context admission with a retained policy | 0.003 | 0.057 |
| Genesis preparation with fresh program and policy | 0.093 | 9.248 |
| Genesis preparation with retained program and policy | 0.008 | 2.620 |
| Archived genesis initialization in memory | 2.730 | 2.777 |

The reproduction archive binds the exact source, fixture projections,
library receipts, independent expected results and raw samples.
The verifier recomputes quantiles and rejects changed products,
missing samples and altered quantiles. The device qualification and
remaining failure and recovery measurements use the production
completion contract.

[Reproduction archive](evidence/release-policy-admission/policy-admission.tar.xz) ·
[Manifest](evidence/release-policy-admission/policy-admission.json) ·
[Verifier](evidence/release-policy-admission/verify-policy-admission.py)

## Migration recovery across program and profile changes

Ten guest Journal schedules exercise migration from the legacy
semantic profile to the command profile. The source arrives as wire
0.7, and its canonical retained program uses the compatible wire
0.4 format. The target uses wire 0.8. The migration adds an empty
entity type, so the state identity stays equal while the schema and
history advance. The schedules cover prefixes of 1, 8, 32 and 128
actions at two entities, with two more runs at 256 entities and
eight actions. The endpoint links the optimized libraries from the
locked Nix release.

The harness exercises a refusal before Journal compare-and-set and
a lost acknowledgment after actual publication. Reopening the Journal
either retries the original uncommitted migration or recognizes the
already published event. A separate process prepares an old-program
action at the shared parent. Its commit is refused after the
migration. After restart the retained old action is refused again
because a different event follows its parent.

Continuation from the migrated head checks the exact target metadata.
Fresh establishment also checks the snapshot for a different program
under the same schema. The alternate legacy profile establishes its
own Session and reproduces the ordinary reference observation. The
stricter program's constraint rejects that snapshot. A separate
Journal with the same initial data and a different evidence policy
has a different origin and refuses the original Session basis.

All 374 events matched reference execution through the ordinary
InMemory Store, including 354 prefix actions, ten migrations, and
ten successor actions, with 20 distinct command occurrences. The
new process reproduces the original migration reply after the later
target action. Both injected delivery failures retain that reply
for exact retry. After delivery, the older migration stays
quarantined. The latest target action recovers with a current
continuation. Both Journals retain their exact file inventories
across restart, and data and behavior replay pass through the final
head.

Each row below gives the observed range in milliseconds across the
applicable schedules. The runs retain one observation per
fault-path interval and reported prefix operation.

| Interval | Lowest observed | Highest observed |
| --- | ---: | ---: |
| Source Session establishment | 5.941 | 700.291 |
| Migration preparation | 0.786 | 46.328 |
| Initial publication attempt with injected fault | 8.599 | 168.656 |
| Reconciliation after reopening the Journal | 8.626 | 943.893 |
| Retry after refusal before publication | 7.494 | 106.412 |
| Fresh establishment under the alternate profile | 12.383 | 693.580 |
| Refusal of the stricter program under the same schema | 12.047 | 647.527 |
| Cold recovery of the original migration after the target action | 32.639 | 990.330 |
| Delivery with an injected partial write failure | 0.029 | 0.068 |
| Delivery with an injected flush failure | 0.014 | 0.044 |
| Durable delivery retry of the original response | 3.042 | 4.401 |

The archive includes raw Journal files, delivery bytes, complete
original outcomes, timing receipts and the reproducible harness.
The verifier rejects changed acceptance, duplicate occurrence collapse
and changed delivery bytes. These are elapsed guest process and I/O
observations. The deployment device procedure covers physical
interruption and durability.

[Reproduction archive](evidence/release-migration-lifecycle/migration-lifecycle.tar.xz) ·
[Manifest](evidence/release-migration-lifecycle/migration-lifecycle.json) ·
[Verifier](evidence/release-migration-lifecycle/verify-migration-lifecycle.py)

## Composed failure runs on the corrected candidate

The two fault matrices now ran through the locked static release
libraries of `5d4e3c5a577e9419ea7337163afbbe7a9889e3ef`.
The Rust harness sources match the earlier action and migration
campaigns. The corrected library build differs from the earlier
one in Core. The run used guest ext4 at `/` on `/dev/vda2`, a pinned
worker and separate controller CPUs.

In the ten action schedules, 364 events and 728 command occurrences
matched their original products. In the ten migration schedules, 374
events and 20 command occurrences matched. The fresh processes
recovered the original accepted outcomes and correctly declined
continuation from the stale outcomes. Each set ran twenty actual
sink failures, with the original reply delivered exactly on retry.
The bound before and after inventories verify that fresh recovery
did not append or alter any Journal file.

Across both earlier campaigns and the corrected runs, 1,666
retained files matched byte for byte. Forty outcome reports matched
after removing their measured timing fields. The archive retains all
observed elapsed intervals and process receipts. A build-shell setup
reported a missing offline dependency. The first run overlapped a
retry that replaced its executable, which left one schedule incomplete.
Both matrices were then built and run serially in new private
directories. The packet preserves the incomplete run's failure receipts.

These guest checks exercise the actual Journal adapter and bounded
host and sink failures. The device interruption procedure and the
65 ms p95 acceptance campaign still run on the intended production
storage.

[Corrected matrix archive](evidence/release-corrected-lifecycle/corrected-lifecycle.tar.xz) · [Artifact manifest](evidence/release-corrected-lifecycle/corrected-lifecycle.json)

Reproduce the offline comparison by extracting `review.py` from the
archive and passing the archive, manifest, and an evidence checkout
with the published earlier campaigns.

```sh
python3 -B review.py --repo /path/to/evidence-checkout \
  --packet corrected-lifecycle.tar.xz --manifest corrected-lifecycle.json
```

## Composed failure runs with 256 objects

The fixture-corrected source `02936f349569b0e466331d2ed6f23a57bb824734` ran the
existing action and migration harnesses with 256 objects on guest ext4.
Both suites use the existing 1, 8, 32 and 128 operation points. At each
point one schedule refuses the first publication attempt and one loses
its acknowledgement after publication. The action fault occurs at the
specified operation. The migration fault follows that many prefix actions.

Across the 16 schedules, ordinary InMemory Core
and the actual Journal matched 700 events and
708 original command occurrences. The
fresh recovery processes handled 32 performed
sink failures and delivered the original bytes on retry. The losing
operation stayed refused and the earlier accepted reply could be recovered
while the exact latest head remained current. All before- and
after-restart Journal file bindings agreed.

The four 8-operation schedules also matched
108 Journal and delivery
files from the preceding campaign. The table gives the measured
single-run intervals at the 128 operation point. Session recovery
measures the recovery call. Restart process time includes its setup
and the recovery and replay checks.

| Route | Fault | Prefix operations | Session recovery (ms) | Restart process (s) | Durable delivery retry (ms) |
| --- | --- | ---: | ---: | ---: | ---: |
| Action | Before publication | 127 | 5501.5 | 24.38 | 4.64 |
| Action | Lost acknowledgement | 127 | 5551.8 | 24.12 | 3.78 |
| Migration | Before publication | 128 | 5537.0 | 26.47 | 14.11 |
| Migration | Lost acknowledgement | 128 | 5620.5 | 25.99 | 4.56 |

The saved reports retain individual operation times, fault and retry
intervals, sampled process memory, exact delivered bytes and Journal
files. The resident five-cell p95 and physical interruption requirements
use the intended deployment environment.

Extract the archive and run `python3 -B review.py .` to repeat the
original file, command and recovery comparisons.

[Large-population fault and recovery archive](evidence/release-large-lifecycle/large-lifecycle.tar.xz) · [Manifest](evidence/release-large-lifecycle/manifest.json)

## Composed failure runs on the selected candidate

The selected source repeated all 16 controlled action and migration
recovery schedules with 256 objects on guest ext4. The original harnesses
exercise publication refusal and lost acknowledgement at the 1, 8, 32 and
128 operation points. Fresh processes recover the original replies and
repeat exact history and command checks.

The run verified 700 events, 708 command occurrences and 32 performed
delivery failures. After each restart, the Journal inventory matched
its state before restart. Across all schedules, 1,552 original files
matched the archived predecessor byte for byte. All 32 operation and
recovery reports matched after masking just the listed duration values.
The verifier rejected a changed reply binding.

| Route at the 128 operation point | Publication fault | Session recovery (s) | Full restart process (s) |
| --- | --- | ---: | ---: |
| Action | Refusal | 2.87 | 14.67 |
| Action | Lost acknowledgement | 2.83 | 14.22 |
| Migration | Refusal | 3.16 | 14.91 |
| Migration | Lost acknowledgement | 3.14 | 14.40 |

Each timing is a single guest observation. The full restart process
includes setup, replay, reconciliation and delivery checks. The intended
deployment environment still requires the five resident p95 trials and
interrupted-write recovery qualification.

[Selected-source archive](evidence/release-selected-large-lifecycle/selected-large-lifecycle.tar.xz) · [Artifact manifest](evidence/release-selected-large-lifecycle/manifest.json) · [Original baseline](evidence/release-large-lifecycle/manifest.json)

## Noncommitting recovery across retained history

The corrected release libraries recovered 48 original observations in
each of two guest campaigns. At prefixes of 1, 8, 32 and 128 writes,
workers retained a successful read, a typed binding refusal and an
evaluation error under legacy or trusted-v2 genesis. The workers exited
after persisting operation support and before delivering a reply. New
processes recovered at the original head and again after a later writer
appended an event. In the latter case the old expected head was refused.

The shipped CLI independently evaluated the original snapshots. Every
recovery matched the original response bytes and diagnostics. In each
campaign, 96 partial-write or flush failures preceded successful retries.
All retries retained the same authoritative filenames and bytes. The two
campaigns matched across all retained Journal inventories. The offline
review rejected a substituted reply, a stale recovery head and missing
support.

Each table entry is the range of medians across the two genesis formats
and two campaigns, in milliseconds. Each median uses the three observed
outcomes. The interval measures Session recovery after opening the Store
and reading the actual head.

| Prior writes | Original head | After a later write |
| --- | ---: | ---: |
| 1 | 7.7–8.3 | 11.0–11.6 |
| 8 | 33.6–34.3 | 37.4–38.8 |
| 32 | 121.7–123.3 | 125.4–129.9 |
| 128 | 468.7–497.6 | 476.9–484.8 |

This covers a scoped restart lifecycle on guest ext4. Production latency,
device interruption and whole-source correspondence remain open.

[Reproduction archive](evidence/release-observation-prefix/observation-prefix.tar.xz) · [Manifest and results](evidence/release-observation-prefix/manifest.json)

## One Journal across five wire versions

The corrected release runs wire 0.4 through 0.8 in one Journal.
Four schema migrations add empty declarations and preserve the state
identity while advancing the immutable history. The same chain
exercises updates, unchanged content, lifecycle creation, a query
count, declared reads, binding refusals and duplicate commands.

The ordinary in-memory Store supplied the expected responses and
events. The public Journal Session path matched those originals.
A new process checked data and behavior replay over all nine events,
then recovered sixteen original responses. It performed sixteen
partial write failures and sixteen final flush failures before
delivering each original response. Eight previously committed
operations correctly remained without continuation. All twenty-seven
Journal files and both command occurrences retained their original
bytes or identities.

A control omitting the historical migration at position five
refused Session establishment after four checked events. That control
and the successful recovery preserved the complete Journal inventory.
[Reproduction archive](evidence/release-profile-migration-chain/profile-migration-chain.tar.xz) · [Artifact manifest](evidence/release-profile-migration-chain/profile-migration-chain.json)

This composition run covers the exercised operations and the v2 none
policy. The whole-source correspondence and intended-device
qualification remain release gates.

## Five wire versions on the corrected release build

The corrected resident host build and Linux musl package build
reproduced the five-wire Journal campaign byte for byte. The
workflow starts from wire 0.4 under the trusted-none policy and
advances through wire 0.8. Four schema migrations and five
actions produced nine events. The new processes recovered 16
original replies after a short write and a final flush failure
on each reply. All 27 Journal files remained exact.

Both builds also matched all 55 data reports, 55 behavior
reports and 55 command pages for the ranges across the ten
history positions. The nine pages through the command event
from earlier positions contain both original occurrences.
The checker refused a missing interval, the loss of one
occurrence and a substituted history endpoint with the same
state identity.

The retained operation table records the observed reply and
continuation for each of the 16 operations. These results cover
the exercised profile transitions and recovery paths. The
whole-source P8 composition and intended-device qualification
remain release requirements.

[Reproduction archive](evidence/release-corrected-profile-composition/packet.tar.xz) · [Manifest and operation evidence](evidence/release-corrected-profile-composition/manifest.json)

## Quiesced backup and recovery on another ext4 volume

The corrected release restored a nine-event Journal across five wire
versions from one guest ext4 device onto another. The backup included
all 27 Journal files and the serialized module and migration sources.
The restore checked file bytes, ownership and permissions before
opening the Journal. The host retained the expected origin and head
separately. The restored store reproduced all sixteen original
responses and both historical command occurrences. Its Journal bytes
were unchanged by replay and recovery.

The restored Session then committed one action. Its exact invocation,
event, head and command stream matched the ordinary InMemory Store
path. A fresh process delivered the new operation's original response
and replayed all ten events. The old files were unchanged and the two
new command occurrences had their own identities.

An older backup with position eight had the same state identity as
position nine. Core could establish a Session at the verified older
head and refused establishment against the independently selected
newer head. A separate control omitted a historical migration and
failed at the original boundary. The original source Journals were
unchanged throughout the rehearsal.
[Reproduction archive](evidence/release-relocated-journal/relocated-journal.tar.xz) · [Artifact manifest](evidence/release-relocated-journal/relocated-journal.json)

This exercises the runbook's quiesced backup and recovery procedure
on the guest. The deployment device's actual interruption behavior
remains a separate acceptance requirement.

## Continuing after recovery of a migration that required approval

The frozen release reproduced the archived approval fixture through
an ordinary acknowledged migration and through an injected support
directory sync error. The second Journal retained its exact signed
support and had no migration event before recovery. Both were
copied onto a separate ext4 volume and opened by a new process. The
uncertain case retried the same original approval and published the
migration once. The restored migration could continue on the exact
target schema and commit the same action as the ordinary reference.

A further restart replayed all ten events in each case and recovered
both replies. The historical migration retained its original
authenticated acceptance. Its earlier head could not authorize more
work, and using it as the independently expected current head was
refused. Eight partial writes and eight final flush failures preserved
the original acceptance receipts and allowed exact reply delivery
to new sinks. Both paths ended with the same fourteen Journal files,
byte for byte.
[Reproduction archive](evidence/release-approved-migration-continuation/approved-migration-continuation.tar.xz) · [Artifact manifest](evidence/release-approved-migration-continuation/approved-migration-continuation.json)

This exercises a published approval policy through recovery and
continuation. It supplies composition evidence for the frozen
candidate. Whole-source correspondence and device interruption
qualification remain open.

## Cross-profile and approved migration recovery on the selected source

The selected release libraries ran both archived migration compositions
on guest ext4. The complete result documents, including their Journal
contents and original replies, matched the published baselines byte for
byte.

| Composition | Selected-source result |
| --- | --- |
| One Journal from wire 0.4 through 0.8 | Four schema migrations and nine events replayed. A fresh process recovered 16 original replies after interrupted writes and flushes. Eight historical acceptances gave no continuation. Omitting the archived migration stopped replay at position five. |
| Approved migration, recovery and continuation | Both the acknowledged case and the case with an injected support-directory sync error reopened on a separate guest ext4 volume. Each reached ten events, rejected a stale expected head and retained the original approval. Both finished with the same 14 Journal files. |

These cases bind the existing integration comparisons to the selected
source. They supply evidence for the exercised P4–P8 routes. Complete
native correspondence and the intended deployment interruption
qualification remain open.

[Selected composition archive](evidence/release-selected-migration-composition/migration-composition.tar.xz) · [Artifact manifest](evidence/release-selected-migration-composition/manifest.json)

## Upgrade rehearsal from the published v0.16.0

The official v0.16.0 tag points to `63a8c164523275e06ac1d7dc5330db4a899c9d99`. The
candidate package also reports engine version 0.16.0 and identifies
its source as `5d4e3c5a577e9419ea7337163afbbe7a9889e3ef`. The two official
and candidate CLI executable digests are recorded in the archive.
[Published v0.16.0 release](https://github.com/kallistoteles/behavior-ir-core/releases/tag/v0.16.0)

The native engine compiled from tagged source produced nine events
and four migrations across wire 0.4 through 0.8. The corrected
candidate took its exact Store export, checked the original prefix
in memory, then restored it into a private Journal. It recovered
all twelve original invocations and four migration observations
and preserved both command occurrences. The official and candidate
CLIs matched the original replay replies for every invocation.

The first candidate continuation matched the tagged ordinary Store's
original response, event and head. A new process recovered that
response without appending and replayed all ten events. All eleven
historical Journal files were preserved. A wrong independently
expected head stopped validation before the destination Journal
was created. This rehearsal covers the exercised operations and
policy. The production acceptance matrix retains the deployment
and whole-source requirements.
[Reproduction archive](evidence/release-published-016-upgrade/published-016-upgrade.tar.xz) · [Artifact manifest](evidence/release-published-016-upgrade/published-016-upgrade.json)

## Upgrade and backup restore on the exact v0.17.0 preview

The v0.17.0 preview at `57a6f053087b26e554daf79c4617479dbc2022bc`
rehearsed the published v0.16.0 upgrade using the official v0.16.0
CLI, the tagged native probe, and the original Store export. It
reproduced nine events, four schema migrations, 16 original observations
and both command occurrences across wire versions 0.4 through 0.8.
Both packaged CLIs replayed all 12 original invocations. The continued
Journal reached event ten with the original reply and event bytes and
retained all eleven historical files.

After closing the Journal, the rehearsal copied its 13 files to a
separate guest ext4 volume and verified their bytes, ownership and
permissions. A new process recovered the event-ten reply against the
independently expected head without appending. The original and restored
Journal inventories matched before and after the recovery. A separate
event-nine backup was refused against the event-ten head and both copies
retained their files. The prepublication wrong-head control also passed.

The run exercised upgrade, quiesced backup and recovery on the two guest
volumes. Intended-device interruption and whole-source correspondence
remain release requirements.

[Versioned upgrade and restore evidence](evidence/release-integration-preview-upgrade/manifest.json)

## Restart and migration recovery on the read-recovery preview

The endpoint built from `955b86227d2c04a648a508381511807786dc9631` recovered the original
reply at all 16 checkpoints in the full guest ext4 campaign. The review
compared the exact history, Journal file inventory and file contents to
the frozen originals before and after each restart. A separate review
refused a copied checkpoint with missing recovery support and refused
the diagnostic profile as deployment evidence.

| Objects | Initial events | After 1 | After 8 | After 32 | After 128 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 0.056 s | 0.084 s | 0.177 s | 0.556 s |
| 256 | 8 | 1.210 s | 1.595 s | 3.085 s | 9.254 s |
| 2 | 128 | 0.634 s | 0.566 s | 0.662 s | 1.061 s |
| 256 | 128 | 8.963 s | 9.263 s | 10.995 s | 19.988 s |

Each duration is one native process recovery at the specified prefix.
The receipts also retain establishment time, cumulative operation time,
sampled memory and Journal storage. The five resident latency trials
retain their original 2-of-5 result at 65 ms p95.

Both the host and Linux musl builds reproduced the complete archived
migration results byte for byte. Across wire 0.4 through 0.8, each run
replayed four migrations and recovered 16 original replies. It retained
both command occurrences and refused missing migration material at
position five. The approval-required case also retained the original
approval after an injected support-directory sync error. A new process
on a separate guest ext4 filesystem recovered it and continued to the
same tenth event. The fourteen final Journal files matched exactly.

The results cover the tested P4–P8 routes and process recovery on the
guest. The intended device interruption and the complete native
correspondence remain open.

[Prefix review](evidence/release-read-recovery-lifecycle/guest-prefixes.json) · [Migration checks](evidence/release-read-recovery-lifecycle/migration-checks.json) · [Reproduction archive](evidence/release-read-recovery-lifecycle/recovery-composition.tar.xz) · [Checksums](evidence/release-read-recovery-lifecycle/SHA256SUMS)
