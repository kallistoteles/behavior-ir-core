# Core release decision

**Production release remains on hold.**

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

The rebuilt endpoint matched 21 original products and two complete observations
and recovered the exact response after restart without appending an event in
the guest smoke test. Use the rebound kit for the full intended-host run.
[Smoke receipt](evidence/release-legacy-read-recovery/guest-smoke.json). [Rebound deployment kit](evidence/release-read-recovery-deployment/qualification-kit.tar.xz)
[Current release gates](release-acceptance.md#remaining-work-for-release).

The device collector was rebuilt against this candidate’s release libraries.
It matched all 11 native recovery cases and rejected all three changed
recovery controls in quiesced snapshots. The actual interruption
campaign remains open. [Device capture kit](evidence/release-read-recovery-device-review/device-capture-kit.tar.xz) · [Snapshot rehearsal](evidence/release-legacy-read-recovery/device-rehearsal.json)

## Earlier v0.17.0 preview builds

The earlier qualification run used the v0.17.0 preview
at `57a6f053087b26e554daf79c4617479dbc2022bc`, tree
`acf696bfce094e11b2af31ffe2f3fb80326d4efc`, with its matching
deployment kit. The guest rehearsal matched every original result
and recovered exactly after restart. Two of five trials met
65 ms p95. [Preview kit](#frozen-deployment-workload-for-the-versioned-preview) ·
[Release checklist](#finish-the-production-release)

The earlier qualification baseline is
`3c5e126609f2c3785505667619fb3a4cffbfa5df`, tree
`b22a1ce389bca34605a6e798ed94f186453a5ad5`. Its checked package,
fresh rebuild and guest deployment kit remain available for the
archived results. [Earlier package](evidence/release-backend-predecessor/backend-predecessor-candidate.tar.xz) ·
[Earlier rebuild](evidence/release-predecessor-closeout/rebuild-manifest.json) ·
[Earlier deployment kit](#run-the-frozen-campaign-on-the-deployment-host)

The fixture-corrected predecessor and earlier guest runs retain the source
identities recorded in their original reports. [Earlier package](#package-with-the-consumer-fixture-correction) · [Earlier guest comparisons](readiness.md#earlier-guest-latency-comparisons) · [Archived CommandIntents replay](release-conformance.md#archived-commandintents-uniqueness-replay)

The original frozen binary passed all five latency cases in each of two controlled guest
campaigns. The highest p95 values were 61.422 ms and 63.063 ms against the
65 ms limit. Earlier guest campaigns recorded latency misses. The open release
gates are the complete P1–P8 correspondence, qualification on the intended
production host, and independent acceptance of the final evidence.

The [release acceptance matrix](release-acceptance.md) maps all functional
requirements and success criteria to the exact candidate and its evidence.

The original candidate was source commit `42003d56d72d38ef83177634b52a956372626cd4` and tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010`. Its qualification receipts remain linked below. [Source patch and qualification](status-720-archive-release-qualification.md)

## Review the exact release source

The GitHub comparison exposes all 27 changed paths relative to the
merged PR 46 runtime at `395c6fc2296cce60b85f1c0f28ec9577437c5292`. The
review commit `d6558a2396ec1a6c242a4bf9892ca9659f701bc5` has exactly
the candidate tree `3071b6b162bee496eb075737a2b9c31be7c64d3d`.
Fresh GitHub readback matched all 1,687 tracked entries. Applying its
diff to the pinned base reproduced the candidate tree. Reversing the
diff reproduced the base tree. An edited fixture produced a different
tree and failed exact-tree acceptance.
[GitHub source diff](https://github.com/kallistoteles/behavior-ir-core/compare/395c6fc2296cce60b85f1c0f28ec9577437c5292...d6558a2396ec1a6c242a4bf9892ca9659f701bc5) · [Verification results](evidence/release-source-review/results.json)

The review commit has the merged runtime as its parent. To reproduce the
recorded qualification artifacts, build from `5d4e3c5a577e9419ea7337163afbbe7a9889e3ef`
using the source archive below, since the release manifest records that
original commit. Keep the 65 ms p95, device interruption and source
correspondence gates for final acceptance.

## External Git consumer and the release fixture fix

The stock `scripts/check-consumer.sh --rev` failed to compile
the frozen test checkout. `research031_recovery.rs` loaded its
command fixture from the workspace's Core tests. That path is
absent when the release script copies the consumer to a separate
directory. The one-line patch uses the fixture already copied
with the consumer. Its two functions used by the recovery tests
match the workspace fixture.

After applying the patch to an isolated test checkout, all
143 external consumer tests passed against the actual GitHub
review commit `d6558a2396ec1a6c242a4bf9892ca9659f701bc5`. The
downloaded tree matched all 1,687
tracked entries of the earlier candidate, all four Core crates
resolved from that Git commit, and the 80
locked registry packages retained their versions and checksums.
The tests used the packaged candidate CLI. The empty Git cache
received 3,938,665,035 bytes in its pack.

The test run binds the patched consumer harness to the published review tree and exact candidate CLI. The checked package below includes the one-line correction.

[Fixture patch](evidence/release-git-consumer/consumer-fixture.patch) · [Test output and reproduction](evidence/release-git-consumer/git-consumer.tar.xz) · [Manifest](evidence/release-git-consumer/manifest.json)

## Package with the consumer fixture correction

Commit `02936f349569b0e466331d2ed6f23a57bb824734` and tree `d4a12eaccdc7dd1d1d3c3466aeb2e36d9050641b` include the one-line test fixture correction.
The canonical release workflow passed all 13 quality gates and all five release
stages, including its reproducible build check, version check, clean-environment
run and conformance check. All 1,798 workspace tests and 143
standalone consumer tests passed. The pinned build and dependency inputs were
unchanged. All 1,196 conformance members matched the preceding package by file
contents and mode. The static CLI is byte-identical to the preceding build.
It also reproduced all 150 archived replay comparisons.
The last quality gate ran after correcting the local path to the locked
ripgrep. The package retains both logs and records the resumed workflow.

The source archive restores all 1,687 tracked files without downloading the
repository history. The candidate download includes the static Linux x86-64
CLI, conformance archive, release manifest, checksums and the comparison
receipts. Extract it and follow its README to verify the files.

The published v0.16.0 tag still identifies the existing release. The earlier
candidate and its qualification kit below retain the identity of the executed
campaigns. Production acceptance still requires the source correspondence,
the intended host and storage checks, and independent final acceptance.

[Package](evidence/release-patched-package/behavior-core-0.16.0-candidate-02936f349569-linux-x86_64.tar.xz) · [Exact source](evidence/release-patched-package/patched-source.tar.gz) · [Manifest](evidence/release-patched-package/manifest.json)

## Rebuild the fixture-corrected candidate

The published source archive restored all 1,687 tracked files at `02936f349569b0e466331d2ed6f23a57bb824734`.
A clean Cargo target ran the package stages of the stock release workflow.
All four outputs matched the published candidate byte for byte. The earlier
quality run covers the same exact source.

The rebuilt CLI matched complete exit statuses, outputs and diagnostics in
433 frozen cases against the published v0.16.0 executable. The comparison also
reproduced 122 generated replays and two host records. The refreshed catalog
matched 71 Rust files and 19 schemas, including all 70 compiled sources recorded
for Core, Store and Verify in this Linux release build.

The Journal upgrade probe linked to the optimized Rust libraries from that
same build. It restored nine historical events through four migrations,
compared sixteen original observations, and recovered the tenth event in a
fresh process. The previous eleven Journal files were byte-identical after
continuation. A changed expected head was refused before creating the destination.
The deployment host and full source-correspondence requirements remain open.

[Rebuild and compatibility record](evidence/release-published-rebuild/published-rebuild.tar.xz) · [Manifest](evidence/release-published-rebuild/manifest.json)

## Download the candidate package

Download the checked package from the selected source. Its README links the
exact source bundle and records the quality and release checks. The fresh
rebuild reproduced all four distribution files and the 433 frozen public
CLI cases. [Selected package](evidence/release-backend-predecessor/backend-predecessor-candidate.tar.xz) · [Rebuild evidence](evidence/release-predecessor-closeout/clean-rebuild.tar.xz)

The earlier frozen Linux x86-64 candidate is available as a single download.
Its four files are byte-identical across the locked build and an
independent rebuild. The downloaded static CLI passed the packaged
admission, evaluation and replay checks from an empty environment.
All 1,196 conformance files match the tracked source files. The archive
uses the current candidate commit and records the existing engine
version 0.16.0. Keep that commit together with the version when
identifying the package.

[Candidate package](evidence/release-candidate-download/behavior-core-0.16.0-candidate-5d4e3c5a577e-linux-x86_64.tar.xz) · [Download manifest](evidence/release-candidate-download/download.json) · [Download verification](evidence/release-candidate-download/results.json)

Compare the download with the committed
[original release manifest](evidence/release-archived-uniqueness/release-manifest.json)
and [checksums](evidence/release-archived-uniqueness/SHA256SUMS). The
[portable verifier](evidence/release-candidate-download/verify.py)
checks those files separately, unpacks the candidate in a temporary
directory and reruns the shipped checks.

```sh
python3 -B verify.py behavior-core-0.16.0-candidate-5d4e3c5a577e-linux-x86_64.tar.xz \
  --index download.json --published-manifest release-manifest.json \
  --published-checksums SHA256SUMS
```

The acceptance matrix governs promotion of this candidate. The
published v0.16.0 tag resolves to `63a8c164523275e06ac1d7dc5330db4a899c9d99`.
Use the commit qualifier to distinguish the candidate package.
[Upgrade from the published v0.16.0](release-deployment-lifecycle.md#upgrade-rehearsal-from-the-published-v0160)

## Reproduce the candidate

Download the [corrected source archive](evidence/release-archived-uniqueness/archived-uniqueness-source.tar.gz).
The included script verifies the pack and creates a clean, shallow checkout of the
exact candidate, including the corrected commit and all 1,687 tracked files. Git and
Python 3.11 or later are sufficient for restoration. The build uses the pinned Nix shell.
```sh
mkdir core-candidate-inputs
tar -xzf archived-uniqueness-source.tar.gz -C core-candidate-inputs
python3 core-candidate-inputs/restore-source.py core-candidate
cd core-candidate
nix develop --no-write-lock-file --command bash scripts/release-check.sh ../core-candidate-dist
(cd ../core-candidate-dist && sha256sum --check --strict SHA256SUMS)
```

For offline reproduction, populate the locked Nix closure and the Cargo
registry archives while connected. Create an owned shell profile and verify
that the checkout opens the pinned shell offline before starting the gates.

```sh
nix develop --no-write-lock-file --profile ../core-candidate-shell --command true
nix develop --offline --no-write-lock-file --command bash -c 'rustc --version && "$BEHAVIOR_Z3" --version'
```

The initial guest offline preflight stopped at a missing stage0 bootstrap
source. After fetching from the signed Nix cache, the unchanged flake opened
offline on x86-64 Linux. Nix verified all 99 paths referenced by the shell
profile. The corrected candidate passed the release checks with the same locked inputs.

[Offline toolchain log](evidence/release-nix-closure/offline-toolchain.log) ·
[Store verification](evidence/release-nix-closure/store-verify.log) ·
[Closure manifest](evidence/release-nix-closure/closure.json)

Use a new output directory. Compare the package with the
[corrected checksums](evidence/release-archived-uniqueness/SHA256SUMS) and
[build manifest](evidence/release-archived-uniqueness/release-manifest.json).
The build version is `0.16.0`. The existing `v0.16.0` release tag identifies older
source. Use the full candidate commit above to identify this build.

## Review timing and physical recovery for one deployment

After running the frozen preview campaign on the intended host, use
its saved output and separately captured deployment profile in the
consolidated review. Supply an interruption evidence directory when
the device campaign is available.

```sh
spec=specs/038-core-production-readiness
python3 -B "$spec/evidence/release-predecessor-closeout/verify-selected-candidate.py" \
  --deployment /path/to/campaign /path/to/expected-deployment.json \
  --device-evidence /path/to/device-evidence
```

Use the [portable recovery capture kit](release-journal-publication.md#capture-recovery-on-the-intended-device)
to prepare the reference and collect the actual native recovery
artifacts for each test.

The device evidence directory contains `device.json` and one
directory per recorded case. The compact manifest uses the format
`core038.device-review.v1` and the following fields.

- `source` is the tested commit and tree.
- `deployment` is the profile captured on the interruption host. It
  must match the independent expected profile, including the host,
  mount, kernel and CPU placement.
- `scope` is `physical-interruption` for tested device interruptions
  or `rehearsal` for a diagnostic exercise.
- `storage` records `configuration`, `cache` and `interruption_method`
  as descriptions of the actual setup and procedure.
- `cases` lists the distinct case directory names. Each contains
  `expected.json`, `observed.json`, `before-recovery/`,
  `after-recovery/`, the native `recovery.log`, and
  `recovered-response.json` when recovery returned a reply. Use the
  existing [saved snapshots contract](release-journal-publication.md#review-saved-journal-files-directly).

Keep the portable collector's `capture.json`, `recovered-head.json` and
`result.json` with its snapshots and native recovery log. For a portable
capture, the reviewer compares the reported fixture, acknowledgement,
recovery branch, returned head and original response with the snapshot
review. It also checks the recovery log's status marker and records the
exact byte bindings of the native receipts.

The review reopens the pinned deployment kit, recomputes all five
timing verdicts and checks the actual saved Journal inventories
against each independently prepared reference. The deployment
result reports which operation kinds were captured and links each
case to its recovery log by digest. Independent acceptance reviews
the performed interruption procedure and its declared physical
premises, alongside the full source proof requirements.

In the rehearsal the timing check reproduced two passing trials out
of five. Ten fresh snapshot cases from the preview's native probes
passed for creation, actions and migrations in both Journal formats.
Seven controls rejected mismatched host or source, lost acknowledged
publication, a changed history or reply, and a missing recovery log.
The rehearsal preserves the release hold.

[Device snapshot rehearsal and controls](evidence/release-integration-preview-deployment-review/manifest.json)

## Run the consolidated release review

A single command now covers the downloaded candidate and the accumulated
evidence at `fdd267a1d19f7be9a6f5e00222e0445624750be0`. It uses the
earlier independent review of the restored source, archived records,
compiler capture, model proofs and Journal failures. It also checks
the hosted review tree, reruns the shared-ID race and both cross-version
Store lifecycles, and recomputes the original failure and guest timing
receipts.

The recorded run started from a fresh GitHub repository. The earlier
review ran with its native build and Journal checks before the combined
command reused the completed result. The later native probes compiled
from the published evidence against the same candidate libraries.
[Run instructions](evidence/release-current-review/README.md) · [Consolidated result](evidence/release-current-review/results.json)

The intended deployment campaign, full P1–P8 source relations and the
independent reviewer's completion verdict remain release gates.

## Review the latest frozen-candidate evidence

One command checks the previous consolidated review and reproduces 11
later packets on the same candidate. It replays seven scoped kernel
checks, rechecks the prepared-state and Journal source bindings, runs
the exact packaged CLI and recomputes the original guest latency and
archived interruption decisions. Production acceptance is open.
[Run instructions](evidence/release-frozen-review/README.md) · [Results](evidence/release-frozen-review/results.json)

## Reproduce the pinned release evidence

A single review command reads the published inputs at evidence commit
`a3b974056804e9c50daf5265c40e78e4736d4888` and restores the corrected 1,687-file candidate. It
compares the four release files with the locked build receipt and reruns
the CLI, compiler, Lean and guest measurement checks. The review used a
fresh shallow clone and the previous independent rebuild's package files.

The run reproduced all 433 frozen public CLI cases and 150 archived
replay cases. It checked the 13 recorded quality gates and five locked
release steps. Eight scoped compiler and Lean packets reran on the
corrected source, including the composed prepared transition and the
derived read-attribution checks. The run rebuilt the Rust fixture,
reproduced its exact output and repeated the Journal's 14 creation
and eight reader-error cases.

The guest measurement review also checks the tested deployment command,
its recovery results after a latency miss, and the same-volume timing
comparison. The full P1–P8 correspondence and intended host and device
checks remain requirements for independent release acceptance.

The package check refused a copy of the corrected distribution
with its executable replaced by the earlier frozen executable under
the same versioned filename.

[Review command](evidence/release-independent-verification/README.md) · [Results](evidence/release-independent-verification/results.json) · [Package control](evidence/release-independent-verification/control.json)

## Guest rehearsal for the fixture-corrected kit

| Frozen trial | Guest p95 (ms) |
| --- | ---: |
| `02-n2-h8` | 34.500 |
| `03-n256-h8` | 90.796 |
| `04-n2-h128` | 41.954 |
| `05-n256-h128` | 86.171 |
| `06-n256-h8` | 86.760 |

2 of five trials met 65 ms p95 on the diagnostic ext4 volume.
The frozen comparison matched all 3,721 products and all eight
original observations after 682 operations. All six resident
recoveries and sixteen fresh-process prefix recoveries preserved the original
results and Journal. The independent repetition of the offline review returned
the same report and refused a changed expected CPU. Production qualification
still requires the intended deployment host and volume.

[Guest timings and lifecycle receipts](evidence/release-patched-deployment/guest-rehearsal.tar.xz) · [Manifest](evidence/release-patched-deployment/guest-rehearsal.json)

## Run the frozen campaign on the deployment host

The selected kit binds the predecessor-corrected release source `3c5e126609f2c3785505667619fb3a4cffbfa5df`
and its newly compiled resident endpoint. The original cases and their
expected outputs, recovery prefixes and 65 ms p95 threshold retain their
frozen input bindings.

Capture the intended environment from the designated ext4 test volume and
keep the expected profile under the reviewer's control. Use the same
profile to run the selected campaign from this checkout.

```sh
spec=specs/038-core-production-readiness
python3 -B "$spec/evidence/release-backend-predecessor-deployment/verify_deployment_run.py" \
    capture /path/on/test/ext4 --host-label your-host-and-storage \
    --worker-cpu 4 --controller-cpus 6 7 > expected-deployment.json

python3 -B "$spec/inputs/run-performance-campaign.py" /path/on/test/ext4/core-qualification \
    --expected-deployment expected-deployment.json
```

The runner verifies and extracts the frozen kit, runs the resident and
lifecycle workloads and saves the offline review beside the raw
receipts. A latency miss still runs lifecycle recovery and returns exit
2. Exit 0 requires all five p95 values at or below 65 ms. Exit 1 means
a stage or the expected environment did not verify. Keep the output
directory and the separately retained profile.

The [qualification kit](evidence/release-backend-predecessor-deployment/qualification-kit.tar.xz)
requires Linux x86-64, Python 3.11 or later, findmnt, and bubblewrap with
unprivileged user namespaces. Choose available CPUs and keep at least
20 GiB available on the test volume. If needed, realise the pinned Nix
runtime from an approved store or cache.

```sh
tar -xOf "$spec/evidence/release-backend-predecessor-deployment/qualification-kit.tar.xz" \
    qualification-kit/nix-runtime-paths.txt | xargs nix-store --realise
```

The [frozen workload
input](inputs/performance.json) pins the original observations, trial order
and executable. The [selection verifier](inputs/verify-performance-campaign.py)
also checks the guest receipt for this exact candidate.

An earlier command test on the guest's root ext4 volume matched all 3,721
original products and all 682 complete observations. All 22 restarts
matched. Its measured p95 values were 73.908, 93.308, 23.105, 57.111, 62.953 ms in frozen order.
The smallest short-history case had a 68.61 ms commit-with-recovery
interval at its p95 operation. These timings describe the root test
volume. The release gate runs the same command on the intended
deployment host and volume.

[Host profile and offline review](evidence/release-archived-uniqueness/deployment-profile-review.md) ·
[Command run on the diagnostic guest](evidence/release-archived-uniqueness/deployment-command-guest-review.json) · [Timing rows](evidence/release-archived-uniqueness/deployment-command-guest-timings.tar.gz)

### Review an existing campaign

Copy the complete saved campaign directory to the review machine and keep
the independently captured deployment profile outside it. Run the same
entrypoint in review mode. It checks the complete extracted kit against
the selected source and endpoint, recomputes the original product and
recovery comparisons and the five p95 values, and compares the result
with the saved review and stage exit receipts. It reads the saved files
without starting the endpoint or writing to the campaign directory.

```sh
spec=specs/038-core-production-readiness
python3 -B "$spec/inputs/run-performance-campaign.py" /path/to/saved/core-qualification \
    --expected-deployment /path/to/expected-deployment.json --review-only
```

Exit 0 records a verified latency pass. Exit 2 records a verified latency
miss with completed lifecycle checks. Exit 1 means evidence verification
failed. Pair the latency result with the independently selected
production environment and separate interruption receipts when reviewing
release acceptance.

The saved diagnostic guest campaign reverified 3,721 original products, 682 complete observations and 22 restarts from a transferred copy. 2 of the five measured trials met the limit, so the review returned exit 2. [Review and control results](evidence/release-backend-predecessor-deployment/offline-campaign-checks.json)

## Qualification history for the original candidate

Use the [portable qualification kit](evidence/release-cold-host-runtime/qualification-kit.tar.xz)
with its [run instructions](evidence/release-cold-host-runtime/qualification-kit.md)
and [archive checksum](evidence/release-cold-host-runtime/qualification-kit.sha256).
It restores the pinned Python needed to write audit files on a fresh host.
The endpoint and frozen product manifests match the original kit byte
for byte. A run with only the declared sandbox closure reproduced all 21
smoke products and recovered the exact original response. On a subsequent
guest run during the separate Nix release build, the portable kit matched
all 3,721 original product bindings and recovered every resident and
lifecycle prefix. Two of five latency trials met 65 ms. The highest p95
was 82.41 ms. Production latency still requires a run on the intended
host.

[Cold runtime check](evidence/release-cold-host-runtime/cold-runtime-check.json) ·
[Original measurement kit](evidence/release-candidate-qualification/qualification-kit.tar.xz)

After the locked Nix release build finished, the portable kit passed
5 of five latency trials on the same guest, with a highest p95 of
62.180 ms. It matched 3,721 original product bindings and passed
all six resident restarts and 16 lifecycle prefix recoveries.

[Fresh portable timing samples](evidence/release-portable-clean/portable-timing.json) ·
[Timing verifier](evidence/release-portable-clean/verify-timing.py)

The selected release campaign in the [performance input](inputs/performance.json)
defines the candidate source, ordered trials, original product manifests,
65 ms p95 criterion and 1-, 8-, 32- and 128-operation recovery cases.
The deployment environment is pending. The archived guest CPU, kernel and
mount entries below describe the two earlier guest campaigns.

The full guest validation of the kit used worker CPU 4 and controller CPUs 6 and 7
on `/dev/vdb` ext4. It matched 3,721 original product bindings and all six fresh
restarts. The earlier CPU 0 miss remains part of the performance evidence.

| Order | Workload | p50 (ms) | p95 (ms) |
| --- | --- | ---: | ---: |
| 1 | `n2-h8` | 21.676 | 35.143 |
| 2 | `n256-h8` | 57.148 | 61.422 |
| 3 | `n2-h128` | 21.863 | 23.829 |
| 4 | `n256-h128` | 55.550 | 57.527 |
| 5 | `n256-h8` | 55.519 | 58.078 |

[Run summary](evidence/release-candidate-qualification/guest-result.json) · [Raw timings and receipts](evidence/release-candidate-qualification/guest-evidence.tar.xz)

A second campaign from the extracted kit passed all five latency cases, with
a highest p95 of 63.063 ms. A separate lifecycle run recovered byte-exact
results in all 16 cases at 1, 8, 32 and 128 operations across the four
population and history pairs. [Packaged campaign and recovery results](release-deployment-lifecycle.md)

The offline host reviewer recomputes the latency verdict and checks the full
resident and recovery files against the kit used by the campaign. It ran
successfully on both guest datasets. Preserve both result directories from
the deployment host for the same review. [Independent evidence review](release-host-review.md)

The candidate also has a measured invalidation matrix for program and profile
changes and library cache invalidation. It isolates the first invocation and
the warm invocation that follows. [Invalidation measurements](release-invalidation.md)


## Earlier resident performance on guest CPU 0

The complete repeat used the existing frozen inputs, smoke test and five
measured cases. Each measured case contains 128 operations after eight
warmups. The worker stayed on guest CPU 0 and the measurement controller
ran on CPUs 6 and 7. The uninstrumented endpoint binary, durability operations
and guest ext4 mount matched the original campaign. The final row repeats
`n256-h8` in the original order.

| Order | Workload | p50 (ms) | p95 (ms) | 65 ms criterion |
| --- | --- | ---: | ---: | --- |
| 1 | `n2-h8` | 22.017 | 23.641 | Pass |
| 2 | `n256-h8` | 54.902 | 59.771 | Pass |
| 3 | `n2-h128` | 21.391 | 22.731 | Pass |
| 4 | `n256-h128` | 56.907 | 403.346 | Miss |
| 5 | `n256-h8` | 56.084 | 59.375 | Pass |

The operation at the highest p95 rank (`n256-h128`) took
12.918 ms in prepare,
332.599 ms in commit with recovery and
57.798 ms in delivery. These are elapsed phase
times for that operation. This rerun leaves the cause of the long intervals open.

The complete repeat matched 3,721 original products and six fresh-process
restarts. The original campaign passed two of five and reached 97.080 ms p95.
An intermediate guest scheduler measurement attributed most of the slower
prepare and commit observations to runnable-thread wait. In the separate
CPU-placement diagnostic the same candidate achieved 55.964–60.843 ms p95
across eight measured cases, with 6,016 exact products and eight restarts.
These are results for the observed guest conditions. [Original campaign](status-720-archive-release-qualification.md) · [Scheduler measurement](status-727-guest-scheduler-attribution.md)

## Candidate verification

A new checkout restored from the published corrected source archive passed all 13 quality
gates and all five release checks in one locked offline run with an empty build target.
All four package files matched the preceding qualified candidate byte for byte.
The packed log and receipts can be checked with `python3 verify.py .` after extraction.
[Fresh corrected-source reproduction](evidence/release-archived-uniqueness/continuous-locked-run.tar.gz)

The full release check passed in a fresh checkout under the locked Nix
shell with offline Cargo dependencies and an empty target directory. All
13 canonical gates passed, including 1,797 workspace tests and 143
external consumer tests. All five release steps passed. The rebuilt
executable, conformance archive, manifest and checksums matched the
qualified files byte for byte.

[Full release log](evidence/release-locked-nix/release.log) ·
[Release receipt](evidence/release-locked-nix/release-receipt.json) ·
[Receipt verifier](evidence/release-locked-nix/verify-locked-release.py)

A separate fresh checkout restored from the published archive passed all 13
unchanged canonical gates using the pinned, installed toolchain and a
new Cargo target with locked offline dependency archives. It matched
Stage 720 on all gate counts, including 1,797 workspace tests and
143 external consumer tests. The candidate tree, lockfiles and gate
script rechecked unchanged after the run. The locked Nix shell now starts
offline. Independent production acceptance remains open.

[Canonical log](evidence/release-fresh-quality/canonical.log) ·
[Run receipt](evidence/release-fresh-quality/receipt.json) ·
[Receipt verifier](evidence/release-fresh-quality/verify-quality.py)

- All 13 canonical gates passed. The workspace passed 1,797 tests, and the
  external consumer passed 143. The public record comparison reproduced all
  5,132 original results. [Quality and compatibility](status-720-archive-release-qualification.md)
- Journal recovery passed nine process tests and 28 integration tests,
  including 72 forced worker exits and four injected error returns. Sixteen
  further process restarts reproduced the original response and preserved each
  journal. The longest of those restarts took 15.973 seconds. [Lifecycle and recovery](status-722-archive-lifecycle.md)
- Two independent builds produced byte-identical static Linux x86-64 packages.
  The checksums were rechecked, and `engine-info` reported the versions in
  the release manifest. A third build from the restored source matched all four
  package files byte for byte and passed all ten packaged conformance cases.
  [Package manifest](evidence/archive-release-qualification720/release-manifest.json) · [Restored build](evidence/release-candidate-source/build-result.json)
- The extended release-mode property test passed 10,000 generated sequences
  against full reevaluation. Both archived 0.7 and 0.8 histories also passed
  data, behavior and reference-index replay across every interval in the
  migration fixtures. [Schema replay and extended property test](release-prefix-replay.md#fresh-process-replay-across-a-schema-change)

The packaged CLI also matches the published v0.16.0 binary across 433 complete
public cases. Both binaries pass the ten full-record binding expectations.
The current catalog ties the tested release tree to the optimized Core, Store
and Verify sources. [CLI conformance and exact source inventory](release-conformance.md)

The public Rust Session also passed admission, durable publication, delivery
retry and fresh-process recovery on fixtures for all five supported wire
versions. Across 25 recovered results, 13 older accepted operations remained
deliverable while their Sessions refused continuation. [Public Session lifecycle](release-conformance.md#public-session-lifecycle-across-wire-versions)

The compiled recovery and delivery checks now connect the original receipt to
the exact head gates required to resume work. The joined checks cover 1,050
normal-return combinations, and four statements passed a fresh Lean kernel
check. [Recovery through delivery](release-session-restart.md#recovery-through-delivery)

## Repeat of the corrected candidate on guest ext4

The published endpoint completed a second full campaign on the same guest
mount, kernel and CPU placement. Both runs retained the frozen case order,
eight warmups and 128 samples per measured case. Each matched 3,721 original
products and recovered the original response across six resident restarts
and 16 additional prefixes without append.

| Workload | First p50 (ms) | First p95 (ms) | Repeat p50 (ms) | Repeat p95 (ms) |
| --- | ---: | ---: | ---: | ---: |
| 2 objects, 8 history steps | 21.682 | 23.973 | 22.175 | 24.091 |
| 256 objects, 8 history steps | 55.716 | 70.135 | 57.205 | 73.206 |
| 2 objects, 128 history steps | 21.782 | 23.173 | 22.061 | 24.302 |
| 256 objects, 128 history steps | 56.109 | 62.928 | 56.650 | 82.785 |
| 256 objects, 8 history steps, scheduled repeat | 55.645 | 58.630 | 57.425 | 65.776 |

The first run met the 65 ms p95 criterion in 4 of five trials
and the repeat met it in 2 of five. Each campaign retains its
own verdict. The two 256-object, eight-step trials had the same complete
product bindings in both runs. At the p95 rank of the first 256-object,
eight-step trial, the original run spent 19.392 ms in
prepare, 46.452 ms in commit with recovery,
and 4.096 ms in delivery. The repeat spent
12.978 ms, 38.546 ms
and 21.643 ms in those phases. These are elapsed
intervals for two particular operations. The timing packet also records the
phase medians for operations above the limit.

In the repeat's first 256-object, eight-step trial, the median commit
interval was 39.644 ms across all samples and 51.465 ms
among the 21 operations above 65 ms.
This comparison identifies a phase to measure in finer detail.

The intended production host and device still require qualification.

The first repeat launch stopped before running any trial because the pinned
jemalloc path was absent. Restoring the pinned Nix store path allowed the
unchanged endpoint and kit to run. The archive retains that launch failure,
both raw timing matrices and the offline reviews. The full runtime outputs
were verified locally. After extraction, recompute the comparison with
`python3 -B compare_trials.py first repeat`.

[Repeat evidence](evidence/release-archived-uniqueness/corrected-guest-repeat.tar.xz) · [Artifact manifest](evidence/release-archived-uniqueness/corrected-guest-repeat.json)

## Thread and sync timing in the corrected candidate

The diagnostic relinks the frozen Core, Store and Engine libraries with
thread CPU, runnable delay and synchronization timing around the same
prepare, commit with recovery and delivery calls. The original and probed
endpoints each ran a smoke test and the 256-object, 128-step workload
on guest CPU 4. Each matched 833 original products across its two runs and
recovered the two exact responses without appending. The 138 complete
observations in each arm have identical size and content bindings.

The unchanged endpoint measured 60.522 ms p95 with
0 operations above 65 ms. The diagnostic measured
60.169 ms p95 with 2 above 65 ms.
The unchanged endpoint ran first. Differences between these two timings
include run order and guest variation.

The table reports each metric's median across the seven slowest diagnostic
operations minus its median across all 128 operations. The sync wall times
can overlap runnable delay. The remainder is per operation before taking
the medians.

| Phase | Wall (ms) | Thread CPU (ms) | Runnable delay (ms) | Wall remainder (ms) | Sync wall (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prepare | 0.269 | 0.303 | 0.000 | -0.017 | — |
| Commit | 2.797 | 0.491 | 0.007 | 1.269 | 1.217 |
| Delivery | 0.398 | 0.076 | 0.003 | 0.388 | 0.363 |

Both isolated trials met the p95 criterion. The earlier complete guest
campaign's 82.785 ms p95 therefore remains the observation to reproduce
with detailed counters. These measurements describe the smaller tail seen
in the isolated run.

Across all diagnostic samples, commit syncs had a median elapsed time of
13.674 ms. The median for
the 2 operations above 65 ms was
13.469 ms.

The guest counter responded to controlled CPU contention on the selected
worker. The audit retains the raw phase rows, context switches, exact
product and restart checks, and compiler and release-library bindings.
Run `python3 -B analyze_tail.py . earlier-timing.json` after extraction to
recheck the comparison. Deployment latency and device interruption
qualification remain open.

[Attribution archive](evidence/release-archived-uniqueness/corrected-commit-tail.tar.xz) · [Artifact manifest](evidence/release-archived-uniqueness/corrected-commit-tail.json)

### Full frozen order with the same probes

The same instrumented executable completed all five measured trials in
the original order, plus smoke. It matched 3,721 original products,
including all eight observations at 682 operations. Six fresh restarts
reproduced the exact final responses without appending.

| Order | Workload | Earlier uninstrumented p95 (ms) | Instrumented p95 (ms) | Instrumented operations above 65 ms |
| --- | --- | ---: | ---: | ---: |
| 1 | `n2-h8` | 24.091 | 23.330 | 0 |
| 2 | `n256-h8` | 73.206 | 63.197 | 5 |
| 3 | `n2-h128` | 24.302 | 23.489 | 0 |
| 4 | `n256-h128` | 82.785 | 60.833 | 0 |
| 5 | `n256-h8` | 65.776 | 60.586 | 0 |

The diagnostic met the p95 limit in 5 of five trials. Its
highest measured p95 was 63.197 ms in `n256-h8`.
For that trial, the table gives the median of each phase metric among
the seven slowest operations minus its median over all 128 operations.
Sync and lock walls are elapsed time inside system calls. Runnable wait
can overlap those intervals.

| Phase | Wall (ms) | Thread CPU (ms) | Runnable delay (ms) | Wall remainder (ms) | Sync wall (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prepare | 1.771 | 1.756 | 0.005 | 0.031 | — |
| Commit | 5.033 | 1.439 | 0.004 | 0.525 | 0.628 |
| Delivery | 0.477 | 0.031 | 0.002 | 0.237 | 0.218 |

These diagnostic timings have their own scope. The previous uninstrumented
campaign retains its two-of-five verdict. Qualification requires the
unaltered candidate on the intended production host and storage.
The archive retains the exact product bindings, original and instrumented
samples, phase counters and scope. Run
`python3 -B analyze_full.py full earlier` after extraction.

[Full attribution archive](evidence/release-archived-uniqueness/corrected-full-commit-attribution.tar.xz) · [Artifact manifest](evidence/release-archived-uniqueness/corrected-full-commit-attribution.json)

## Latency margin on the unchanged guest endpoint

A third uninstrumented campaign ran the exact same executable, case order
and guest configuration. A separate observer sampled the guest from CPU 2
while the endpoint ran on CPU 4. The campaign met the 65 ms p95 criterion
in 3 of five trials. The worst p95 was 80.644 ms. All 682
complete observation bindings matched the earlier campaigns. Offline
review matched 3,721 original products and verified the exact recovery
after six resident and 16 prefix restarts.

| Frozen trial | First p95 (ms) | Repeat p95 (ms) | Third p95 (ms) |
| --- | ---: | ---: | ---: |
| `02-n2-h8` | 23.973 | 24.091 | 24.607 |
| `03-n256-h8` | 70.135 | 73.206 | 68.355 |
| `04-n2-h128` | 23.173 | 24.302 | 25.052 |
| `05-n256-h128` | 62.928 | 82.785 | 80.644 |
| `06-n256-h8` | 58.630 | 65.776 | 62.250 |

For each failed trial, the next table subtracts a uniform amount from a
single measured phase in each operation. The subtraction is capped at
that operation's phase duration, with all other measured intervals held
fixed. The minimum debit brings at least 122 of 128 operations to 65 ms
or below. A dash means eliminating that entire phase is insufficient.

| Failed trial | Prepare (ms) | Commit with recovery (ms) | Delivery (ms) | Decode (ms) |
| --- | ---: | ---: | ---: | ---: |
| first `03-n256-h8` | 5.135 | 5.135 | — | — |
| repeat `03-n256-h8` | 8.206 | 8.206 | — | — |
| repeat `05-n256-h128` | — | 17.785 | — | — |
| repeat `06-n256-h8` | 0.776 | 0.776 | 0.776 | — |
| observed `03-n256-h8` | 3.355 | 3.355 | 3.355 | — |
| observed `05-n256-h128` | — | 15.644 | — | — |

With savings confined to commit with recovery, both slower
`n256-h128` trials would still exceed the target after a 2 ms
improvement. The calculation measures sensitivity to elapsed time.
Attributing these intervals to specific work inside commit requires
per-operation measurements.

The raw observer samples preserve per-task scheduling statistics, guest
pressure and guest block-device counters. Trial-level deltas cover the
endpoint's sampled process lifetime, including work outside the resident
timed interval. The guest counters include unrelated activity.
Device persistence is checked through the separate interruption gate.
[Linux task counters](https://docs.kernel.org/scheduler/sched-stats.html) · [Pressure counters](https://docs.kernel.org/accounting/psi.html) · [Block statistics](https://docs.kernel.org/admin-guide/iostats.html)

Rerun the timing analysis after extracting the archive with
`python3 -B analyze_headroom.py first repeat observed`. The open
deployment gate still uses the frozen endpoint on the intended
production host with its actual storage device.

[Raw timing and analysis](evidence/release-archived-uniqueness/resident-latency-headroom.tar.xz) · [Artifact manifest](evidence/release-archived-uniqueness/resident-latency-headroom.json)

## Matched guest comparison of the two frozen builds

The earlier and corrected published binaries ran on the same guest ext4
volume, worker CPU and pinned runtime. Each 256-object case ran twice per
binary, with opposite order in the adjacent pairs. Each measured trial
had 8 warmups and 128 samples. The eight trials and two smoke checks
matched 6,058 original products, including all eight observations at
1,092 operations. Each fresh process reproduced the final response
without appending.

| History at start | Earlier binary p95 (ms) | Corrected binary p95 (ms) |
| --- | ---: | ---: |
| 8 | 59.450, 59.509 | 77.415, 73.183 |
| 128 | 57.680, 57.492 | 57.352, 58.662 |

For the 8-step history, the corrected build's p95 exceeded the earlier
build by 17.965 ms and 13.675 ms in the two pairs. The median of the
matched per-operation differences was between −0.671 and 0.804 ms.
The commit-with-recovery p95 increased from 39.973 to 56.890 ms in the
first pair and from 42.159 to 56.173 ms in the second. The corrected
runs shared no operation index above 65 ms. Both actions contributed
to the overruns.
With 128 initial steps, all four measured p95 values were below 59 ms.

For the same two pairs, substituting the earlier run's commit duration
at each matching operation index would lower the corrected total p95
to 62.944 and 64.221 ms. Substituting preparation, delivery or decoding
one phase at a time leaves both above 65 ms. This arithmetic isolates
the elapsed interval that merits investigation. Attribution within commit needs separate timings for CPU work,
synchronization and elapsed waiting.

These isolated measurements reproduce a build-associated short-history
tail under the observed guest conditions. The compiler-wide audit
locates the implementation change in archived replay. Attribution of the guest timing difference remains open.
The release qualification still requires the corrected binary, the
full frozen order, the intended hardware and the separate interruption
checks. Retain the five-trial guest misses and use commit-with-recovery
as the first timing boundary to inspect if the production campaign
also misses its budget.

[Reproduction archive](evidence/release-matched-resident/matched-resident.tar.gz) · [Artifact manifest](evidence/release-matched-resident/matched-resident.json)

## Commit phase timing in the short-history case

An initial diagnostic run overlapped a repository search on the same
guest ext4 volume. The unchanged corrected binary measured 120.724 ms p95,
and guest-wide full I/O pressure occupied 69.9% of the run interval.
The search read 2.73 GB before it was stopped. The run order was restarted
from smoke after stopping the competing search. The first replacement run
with the same binary measured 61.297 ms p95 at 0.8% full I/O pressure.
Both runs matched the original products and recovered the exact response.

The replacement comparison kept the frozen 256-object, 8-step history
case and ran the two diagnostic links in opposite orders between two runs
of the unchanged corrected binary. Three smoke checks and six measured
trials matched 4,215 original products, including all eight observations at
822 operations. Nine fresh processes recovered the exact final responses.

| Binary and measurements | First p95 (ms) | Second p95 (ms) |
| --- | ---: | ---: |
| Corrected release binary | 61.297 | 60.238 |
| Earlier libraries with commit probes | 60.363 | 58.213 |
| Corrected libraries with commit probes | 60.344 | 58.606 |

Median commit thread CPU was 25.60–25.82 ms across the four probed trials.
Median time inside the four measured sync calls was 12.23–13.53 ms, and
median runnable delay was 0.04–0.07 ms. Among each trial's seven slowest
complete operations, median commit CPU increased by 0.31–2.09 ms and
median sync wall time by 0.43–1.09 ms. The sync wall intervals can overlap
the CPU and scheduling intervals.

The completed probe trials measured the smaller tails under the quieter
guest conditions. The previous 73–77 ms short-history results remain
part of the release evidence. Their internal timing distribution remains
open. The replacement campaign measures one isolated case. The production
gate uses the unchanged corrected candidate in the full frozen order on
the intended host and storage.

[Reproduction archive](evidence/release-matched-commit-phases/matched-commit-phases.tar.gz) · [Artifact manifest](evidence/release-matched-commit-phases/matched-commit-phases.json)

## Latency with writes on the same ext4 volume

The corrected endpoint ran the frozen 256-object, 8-event case on the
guest's root ext4 volume. A separately built diagnostic traced the
same Core libraries and workload. Two unloaded diagnostic runs bracketed
two runs with a worker on another CPU overwriting and syncing a private
64 KiB file. The worker paused 8 ms between writes and stopped before the
restart checks.

The seven runs matched 3,502 original products, including
all eight observations for 684 operations. All seven
fresh processes reproduced the original final responses without appending.
The five measured runs each retained eight warmups and 128 samples.

| Run | Complete p95 (ms) | Six sync calls p95 (ms) | Thread CPU p95 (ms) | Runnable delay p95 (ms) | Operations over 65 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Uninstrumented release | 72.416 | — | — | — | 16 |
| Without added writer, first | 84.183 | 43.743 | 42.053 | 0.119 | 46 |
| Same-volume writes 1 | 64.160 | 22.799 | 42.218 | 0.122 | 6 |
| Same-volume writes 2 | 64.079 | 21.308 | 43.883 | 0.179 | 3 |
| Without added writer, last | 62.988 | 17.890 | 41.083 | 0.226 | 5 |

The bounded writer produced smaller tails than the first run without it.
The large original tail was visible in the sync calls; its reproducible
trigger remains open. The phase totals are computed per operation before ranking.
The sync wall intervals can include time spent runnable.

In the first run without an added writer, the median total sync time
was 16.784 ms across all operations and 43.892 ms across
the seven slowest. The corresponding summed thread CPU medians were
39.952 ms and 40.581 ms.

Replacing the measured sync walls with the means of the runs without
the added writer at matching operation positions gives p95 values of
70.837 and
71.875 ms for the two writing runs. This calculation holds the
rest of each sample fixed. The release gate still uses the unchanged
endpoint in the full frozen order on the intended deployment device.

[Reproduction archive](evidence/release-tail-persistence/same-volume-tail.tar.gz) · [Artifact manifest](evidence/release-tail-persistence/same-volume-tail.json)

## Full campaign repeated on the guest root volume

Both full guest runs used the corrected endpoint, the same Linux kernel,
worker CPU 4, controllers 6 and 7, and ext4 on `/dev/vda2`. The two
runs matched the complete observation bindings for all 682 paired
operations. The repeated run used the published deployment command and
matched all 3,721 original products, six resident restarts and sixteen
lifecycle prefix restarts. The independent reviewer reran against the
same captured profile and raw output.

| Frozen trial | Earlier p95 (ms) | Repeat p95 (ms) | Repeat operations above 65 ms |
| --- | ---: | ---: | ---: |
| `02-n2-h8` | 73.908 | 33.986 | 0 |
| `03-n256-h8` | 93.308 | 97.190 | 93 |
| `04-n2-h128` | 23.105 | 23.735 | 0 |
| `05-n256-h128` | 57.111 | 85.767 | 93 |
| `06-n256-h8` | 62.953 | 85.502 | 96 |

The earlier run met the limit in 3 of five trials. The repeat
met it in 2 of five. The same two-object, eight-event workload
measured 73.908 ms p95 in the first run and 33.986 ms in
the repeat. The repeat's three 256-object trials had p50 values of
74.196, 71.497, 70.381 ms. In their 128 measured operations, respectively,
93, 93, 96 exceeded 65 ms. In the first 256-object trial the
commit-with-recovery interval occupied 70.843 ms of the
operation at p95.

This comparison records variation between full runs on the same guest
volume. The timings are wall intervals that include Core execution and
any scheduling or storage delays. The required production campaign
uses the intended host and device.

[Paired raw timings and recomputation](evidence/release-root-ext4-repeat/root-ext4-repeat.tar.xz) · [Artifact manifest](evidence/release-root-ext4-repeat/root-ext4-repeat.json)

## Full guest data-volume campaign after cache cleanup

The original host-kit command ran on the guest data volume with the
frozen endpoint, CPU placement, trial order and 65 ms p95 limit.
Rebuildable Cargo caches from completed quality runs were removed
before the campaign. This freed 7.6 GB and brought the
volume above the kit's 20 GiB minimum. The release files, endpoint
and published quality receipts kept their original byte bindings.

| Frozen trial | p50 (ms) | p95 (ms) | Operations above 65 ms |
| --- | ---: | ---: | ---: |
| `02-n2-h8` | 25.425 | 56.097 | 2 |
| `03-n256-h8` | 58.736 | 82.652 | 33 |
| `04-n2-h128` | 22.825 | 48.510 | 0 |
| `05-n256-h128` | 56.747 | 69.224 | 12 |
| `06-n256-h8` | 58.712 | 68.738 | 16 |

2 of the five measured trials met the limit. Both runs of the offline reviewer returned
the same verdict and verified all 3,721
original products, including all eight observations at
682 operations. Recovery matched
the exact original bytes across six resident and sixteen lifecycle
prefix restarts. The measured wall intervals reflect the workload
on this guest and the concurrent guest storage and scheduling
conditions. In the first 256-object trial, 33 of 128 measured
operations exceeded 65 ms. Holding the other measured phase times
fixed, the minimum uniform reduction in commit with recovery was
17.652 ms. Eliminating decode, prepare or delivery alone left too
many operations above the limit. The performance and physical
interruption requirements still use the intended deployment host
and volume.

[Timing rows and offline recomputation](evidence/release-frozen-post-cleanup/frozen-post-cleanup.tar.xz) · [Artifact manifest](evidence/release-frozen-post-cleanup/frozen-post-cleanup.json)

## One normalization for the state identity and Journal head

An isolated variant of the corrected source reuses the normalized
accumulator for the state identity and the persisted head. Both
outputs use the original encoding. The two-file change also uses
the same construction for migration publication and parent
reconstruction. The baseline and variant were compiled separately
and ran the same frozen workload on guest ext4.

| Order | Build | Complete p50 (ms) | Complete p95 (ms) | Commit p50 (ms) | Commit p95 (ms) |
| ---: | --- | ---: | ---: | ---: | ---: |
| 3 | baseline | 66.138 | 81.094 | 42.375 | 58.239 |
| 4 | variant | 57.988 | 72.301 | 39.043 | 51.893 |
| 5 | variant | 56.173 | 72.831 | 37.598 | 51.654 |
| 6 | baseline | 58.829 | 76.819 | 39.586 | 55.192 |

The complete p95 differences (variant minus baseline) were
-8.793 ms and -3.988 ms in the two run orders. Both variant trials remained above
65 ms. In this short-history comparison, the median commit interval
fell by 3.331 ms and 1.989 ms in the two orders. Forty existing Rust
tests passed for the variant.
Across the two smoke runs and the four measured trials, all
2,810 original products, 548
complete observations and six fresh no-append restarts matched.

The production candidate remains the frozen build. Final acceptance
still requires the full five-trial workload and actual deployment
storage.
[Patch, build identities and complete timing rows](evidence/release-reuse-normalized-head/reuse-normalized-head.tar.xz) · [Artifact manifest](evidence/release-reuse-normalized-head/reuse-normalized-head.json)

## Borrowing checked observations during commit

This comparison starts from the single-normalization build above.
The additional one-file patch keeps a reference to the checked
observation during commit and reads query membership from the
existing JSON value. The same record checks, query result encoding
and durable Journal boundary apply. Both binaries ran under the
same guest profile and matched the original product manifest.

| Order | Build | Complete p50 (ms) | Complete p95 (ms) | Commit p50 (ms) | Commit p95 (ms) |
| ---: | --- | ---: | ---: | ---: | ---: |
| 3 | baseline | 60.644 | 79.097 | 39.875 | 56.347 |
| 4 | variant | 58.331 | 74.181 | 38.807 | 49.682 |
| 5 | variant | 56.892 | 74.123 | 38.120 | 51.864 |
| 6 | baseline | 59.013 | 78.938 | 39.257 | 53.759 |

The complete p95 differences (variant minus baseline) were
-4.916 ms and -4.815 ms. The commit median differences were -1.069 ms and -1.137 ms.
Both variant trials exceeded the 65 ms release criterion. The patch remains diagnostic.
Across the two smoke runs and four measured runs, all
2,810 original products, 548
complete observations and six fresh no-append restarts matched.
The variant passed 71 existing Rust tests. The release manifest
still names the frozen build.
[Patch and timing rows](evidence/release-borrow-checked-observation/borrow-checked-observation.tar.xz) · [Artifact manifest](evidence/release-borrow-checked-observation/borrow-checked-observation.json)

## Recovery, publication and delivery timing in the recurring miss

The exact candidate ran before and after the two instrumented
measurements on guest ext4. The candidate measured 90.5
and 78.0 ms p95. The separately linked diagnostic
measured 83.5 and 80.2 ms p95.
All 2,810 frozen products, 548 original observations and six
fresh-process recoveries matched across the four measured trials
and two smoke runs.

The columns show median elapsed milliseconds across all 128 operations
and across the seven slowest complete operations in each diagnostic
trial. Rows can describe subintervals of the same operation.

| Interval | First, all | First, slowest seven | Repeat, all | Repeat, slowest seven |
| --- | ---: | ---: | ---: | ---: |
| Prepare | 13.7 | 13.8 | 13.4 | 13.3 |
| Check original response and provenance | 5.0 | 4.9 | 4.9 | 4.9 |
| Build the recovery envelope | 0.5 | 0.5 | 0.5 | 0.5 |
| Encode the recovery envelope | 2.5 | 2.5 | 2.4 | 2.4 |
| Validate it with the closed reader | 1.9 | 1.9 | 1.9 | 1.8 |
| Synchronize the recovery file and directory | 8.0 | 20.2 | 7.5 | 15.6 |
| Synchronize the transition file and directory | 7.2 | 7.4 | 6.8 | 15.5 |
| Synchronize the delivery file and directory | 4.4 | 25.1 | 4.1 | 12.6 |

The slower operations spent more time in synchronization during
recovery support and delivery in both runs. Transition synchronization
also grew in the second run. The two recovery codec intervals changed
little. Subtracting both intervals from each observed operation still
gives 79.1 and
76.0 ms p95.
That calculation holds the other recorded intervals fixed. It is an
attribution check for this guest and workload. The next acceptance
measurement uses the exact candidate on the intended host and storage.

[Timing rows, diagnostic sources and product bindings](evidence/release-commit-splits/commit-phases.tar.xz) · [Manifest](evidence/release-commit-splits/manifest.json)

## Disk-backed and memory-backed diagnostic

The frozen endpoint from `02936f349569b0e466331d2ed6f23a57bb824734` executed the
256-object, eight-event workload on the same guest and worker CPU. Two
ext4 runs bracketed two tmpfs runs. The binary, sandbox, workload,
eight warmups, 128 measured operations and LegacySync call sequence
were identical. Each run checked the complete original products and
opened the Journal in a fresh process. Including the two smoke runs,
all 2,810 original products, 548 observations and
6 fresh-process recoveries matched.

| Order | Volume | Complete p50 (ms) | Complete p95 (ms) | Prepare median (ms) | Commit and delivery p95 (ms) | Guest full I/O pressure |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | ext4 | 66.708 | 89.265 | 13.472 | 75.861 | 6.58% |
| 2 | tmpfs | 35.308 | 39.260 | 12.574 | 25.464 | 0.35% |
| 3 | tmpfs | 36.198 | 38.465 | 12.705 | 25.507 | 0.01% |
| 4 | ext4 | 64.953 | 82.283 | 13.833 | 68.178 | 2.27% |

The commit and delivery p95 ranks their sum within each operation.
Guest-wide full I/O pressure divides the change in the Linux full I/O
pressure counter by the complete trial-run interval, including
initialization and original-product capture. The memory-backed comparison
changes the filesystem implementation and storage latency together.

On this guest, complete p95 ranged from 82.283–
89.265 ms on ext4 and 38.465–
39.260 ms on tmpfs. The deployment gate uses all five
trials on the intended ext4 device. Firmware, filesystem options and
device behavior must be captured on that host.

Run `python3 -B analyze.py .` after extraction to recompute the table
inputs and compare the retained product manifests with their freeze.

[Guest comparison archive](evidence/release-storage-isolation/storage-isolation.tar.xz) · [Manifest](evidence/release-storage-isolation/manifest.json)

### Synchronization calls in the heavy ext4 case

The frozen endpoint ran the 256-object, eight-event workload on the same
ext4 guest with and without tracing. Both runs matched all 692
frozen products and recovered the original response in a fresh process
without appending. The untraced p95 was **92.158 ms**. The traced
p95 was 98.229 ms and includes tracing overhead.

Each of the 136 traced operations, including eight warmups,
completed the same six calls in order. Recovery support and transition
publication each synced a staging file before its rename and the directory
afterward. The delivery sink synced the response file and its directory.
Two additional syncs of the accepted event and Journal directory between
operations belonged to the independent audit after the completion timer.

| Timed barrier | Median (ms) | Median among the seven slowest traced operations (ms) |
| --- | ---: | ---: |
| Recovery support file | 4.790 | 20.544 |
| Recovery support directory | 2.549 | 2.742 |
| Transition file | 4.295 | 7.896 |
| Transition directory | 2.607 | 2.243 |
| Delivered response file | 4.019 | 8.235 |
| Delivered response directory | 2.485 | 2.611 |

The median sum of the six observed sync durations was
21.582 ms. In the slowest seven traced operations the median sum
was 55.921 ms. The recovery support file had the largest
increase. The trace confirms the ordering and shows where this guest spent
time. The complete storage qualification still runs on the intended
production host with the frozen 65 ms per-cell target.

An initial trace that also captured file opens exceeded the diagnostic
process's file-size limit. The accepted repeat captured synchronization
and rename only. After extracting the archive, run
`python3 -B analyze.py .` to reproduce the measurements and
`python3 -B check_controls.py .` to verify the rejection controls.

[Trace and product receipts](evidence/release-journal-sync-cost/journal-sync-cost.tar.xz) · [Artifact manifest](evidence/release-journal-sync-cost/manifest.json)

## Deployment kit for the exact predecessor-check candidate

The portable kit binds source `3c5e126609f2c3785505667619fb3a4cffbfa5df` to its freshly
compiled resident endpoint and the original frozen workload. The same 65 ms
p95 gate and exact recovery and observation checks run from the extracted kit.
The guest rehearsal matched 3,721 original products and
682 complete observations. All
6 resident and 16 prefix
recoveries matched. Independent offline review reproduced the report and
refused a changed expected worker CPU.

| Frozen trial | Guest p95 (ms) | 65 ms gate |
| --- | ---: | --- |
| 2 objects, 8 events | 32.542 | Pass |
| 256 objects, 8 events | 77.055 | Miss |
| 2 objects, 128 events | 23.526 | Pass |
| 256 objects, 128 events | 73.361 | Miss |
| 256 objects, 8 events again | 70.769 | Miss |

2 of five guest trials met the latency gate.
In the missed trials, median commit-with-recovery time ranged from 39.4 to 40.6 ms among the other 121 operations and from 55.3 to 60.2 ms among the seven slowest complete operations.

This exact candidate has a portable kit for the intended host. Production
qualifies the intended host, storage and interruption procedure and requires
the completed source relations and independent sign-off.

[Portable deployment kit](evidence/release-backend-predecessor-deployment/deployment-inputs.tar) · [Guest rehearsal receipt](evidence/release-backend-predecessor-deployment/report.json) · [Raw guest evidence](evidence/release-backend-predecessor-deployment/guest-rehearsal.tar.xz)

## Matched staged-file synchronization comparison

The existing candidate and a one-line experimental change executed the same
256-object, eight-event frozen trial on guest ext4. Each timed run checked
692 exact original products and recovered the original response in a fresh
process. Two additional traced smoke runs confirmed the selected staging-file
syscall and the original directory and reply synchronization calls. The
latency trials ran without tracing.

| Run | Staging file sync | Complete p95 (ms) | 65 ms gate |
| ---: | --- | ---: | --- |
| 1 | Full | 89.737 | Miss |
| 2 | Data-only | 85.352 | Miss |
| 3 | Data-only | 79.783 | Miss |
| 4 | Full | 82.054 | Miss |

The full-sync minus data-only p95 differences were 4.385 ms and 2.270
ms in opposite run orders. The data-only variant missed the predeclared screen. The release candidate retains full staging-file synchronization.

A separate traced run of the existing candidate also matched the frozen products. The four Journal syncs had a combined median of 14.668 ms among the other 121 operations and 31.725 ms among the seven slowest complete operations. The corresponding median of the rest of the commit interval was 30.579 and 30.516 ms. The transition-file sync rose from 4.325 to 14.331 ms, and the reply-file sync from 4.053 to 13.558 ms. In the earlier traced cohort the largest increase was in the recovery-support file sync. The measured phase costs vary across guest cohorts. [Earlier synchronization trace](#synchronization-calls-in-the-heavy-ext4-case)

Data-only synchronization has narrower metadata guarantees. The process
restart results describe the tested guest and leave deployment-device
power-loss qualification open. [Rust file synchronization](https://doc.rust-lang.org/std/fs/struct.File.html#method.sync_data)

[Experiment, frozen observations and independent verifier](evidence/release-staging-sync-comparison/staging-sync-comparison.tar.xz) · [Receipt](evidence/release-staging-sync-comparison/report.json)

## Guest worker placement and the recurring latency miss

The selected release endpoint repeated the 256-object, eight-event
workload on guest ext4. Four trials used the same binary, 65 ms p95
target, eight warmups and 128 measured operations. Moving the worker
between CPUs 4 and 5 also selected a different virtual disk queue. The
controller remained on CPUs 6 and 7.

| Order | Worker CPU | p50 (ms) | p95 (ms) | Operations over 65 ms | Commit median in slowest seven (ms) | Delivery median in slowest seven (ms) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 4 | 63.770 | 82.115 | 60 | 61.231 | 11.646 |
| 2 | 5 | 59.898 | 73.416 | 26 | 54.540 | 5.249 |
| 3 | 5 | 65.719 | 89.872 | 67 | 66.670 | 26.750 |
| 4 | 4 | 61.639 | 83.652 | 53 | 62.285 | 15.258 |

The two CPU 5 trials missed the screening condition. Among the seven
slowest operations in each trial, median preparation ranged from
13.118 to 13.570 ms. The two publication and delivery
intervals varied more. The elapsed phase measurements combine host scheduling, device queue and sync time.

All 2,768 original product bindings, 544 complete observations and
four fresh-process restarts matched. The next acceptance run still uses
the original five frozen workloads on the intended host and storage.

[Paired trial records and verifier](evidence/release-worker-placement/worker-placement.tar.xz) · [Artifact manifest](evidence/release-worker-placement/manifest.json)

## Main integration preview for the next release

The currently published `v0.16.0` tag identifies commit
`63a8c164523275e06ac1d7dc5330db4a899c9d99`. The current GitHub release
workflow requires an accepted commit on `main`, an annotated tag that
matches its workspace version, and green gate and consumer checks. The
merged 038 runtime PRs targeted research branches. [Release workflow](../../.github/workflows/core-release.yml) · [Migration replay PR](https://github.com/kallistoteles/behavior-ir-core/pull/46) · [Journal publication PR](https://github.com/kallistoteles/behavior-ir-core/pull/48)

The preview starts at public main `6e4602b04884` and applies
104 path changes. It preserves the 3,724 historical paths omitted from the
qualification checkout. The three version manifests are the only
differences from the 1,687 paths in the selected source. The preview
uses provisional version 0.17.0 for the public recovery and Journal
interfaces.

The preview rebuilt all four package assets byte for byte. Its CLI
matched 1,111 of 1,112 frozen output streams. The remaining stream
reported the expected new engine version in `engine-info`. All 1,196
conformance archive members matched the selected package. Applying the
archived integration patch to the pinned main index reproduced the exact
preview tree `acf696bfce094e11b2af31ffe2f3fb80326d4efc`.

The preview also has a [completed canonical release check](#full-release-check-on-the-versioned-preview).
Production host, proof and independent acceptance requirements remain
open. The selected qualification source
continues to identify the host kit and the recorded readiness decision.

[Preview patch and evidence](evidence/release-main-integration-preview/integration-preview.tar.xz) · [Artifact manifest](evidence/release-main-integration-preview/manifest.json)

## Check out the exact v0.17.0 preview

Fetch the review branch from the public Core repository. The
preview commit is `57a6f053087b26e554daf79c4617479dbc2022bc`,
with tree `acf696bfce094e11b2af31ffe2f3fb80326d4efc`.
The release process continues to use the accepted main commit and
annotated tag after the remaining gates pass.
[Exact GitHub tree](https://github.com/kallistoteles/behavior-ir-core/tree/57a6f053087b26e554daf79c4617479dbc2022bc)

```sh
git clone --branch research/038-v0.17.0-preview --single-branch   https://github.com/kallistoteles/behavior-ir-core.git core-preview
cd core-preview
git checkout --detach 57a6f053087b26e554daf79c4617479dbc2022bc
git rev-parse HEAD HEAD^{tree}
nix develop -c scripts/release-check.sh dist
```

A direct GitHub fetch by commit resolved the pinned tree.
The fresh checkout contained all 5,411 tracked paths.
Boundary, public-surface, workflow and terminology checks passed.
The hosted checkout rebuilt all four distribution files byte
for byte and passed the remaining release package stages. The
existing complete 13-gate record applies to the same commit. A fresh Cargo cache also resolved the four downstream
Core crates using the hosted preview.

The runbook's readiness link points into the archived specification
tree. The proposed link patch directs it to the readiness ledger
on the evidence branch and applies separately to the frozen preview.
[Hosted checkout and build evidence](evidence/release-integration-preview-hosted/manifest.json) ·
[Runbook link patch](evidence/release-integration-preview-hosted/runbook-link.patch)

## Frozen deployment workload for the versioned preview

The 0.17.0 integration preview has its own release-profile endpoint and
portable deployment kit. The kit preserves the original 65 ms p95 target,
the exact LegacySync products, the order of the five measured trials,
and the 1, 8, 32 and 128 operation restart prefixes. It reuses the same
frozen expected products and checks the new endpoint and package identities.

The guest comparison ran the smoke fixture and the five resident cells
for fidelity. It matched 3,721 original products and 682 complete
observations, and six fresh processes recovered the original responses
without appending. The production campaign still runs on the intended
host and dedicated ext4 test volume. The archive includes the host
capture and run commands. The [host preflight](readiness.md#check-the-deployment-host)
can write the expected profile after the pinned smoke and fresh restart
succeed on the selected volume.

[Portable preview deployment kit and guest evidence](evidence/release-integration-deployment-preview/deployment-preview.tar.xz) · [Artifact manifest](evidence/release-integration-deployment-preview/manifest.json)

## Scoped source proofs on the versioned preview

Fresh Core and Store compiler captures from the 0.17.0 integration
preview matched all 52 compiler excerpts from the selected source.
Lean 4.30.0 rechecked the 138 claims for the predecessor guard,
prepared row observations, invocation observation reuse and migration
reconciliation. The preview's optimized runtime also reproduced all
783 ordered JSON comparisons.

Full P1–P8 source correspondence and the intended deployment checks
remain release requirements. The archived scope and declared premises
for each checker apply to the preview as recorded.

[Preview proof archive](evidence/release-integration-preview-proofs/preview-proofs.tar.xz) · [Artifact manifest](evidence/release-integration-preview-proofs/manifest.json)

## Full release check on the versioned preview

The 0.17.0 integration preview completed all 13 quality gates and all
five release stages. The workspace passed 1,798 tests and the external
consumer passed 143. The final package reproduced the four provisional
release assets byte for byte. The checkout matched the pinned preview
commit before the run and its tracked files were clean afterward.

This establishes the reproducible package and compatibility gate for
the preview. Full source correspondence, the intended-host latency and
interruption checks, and independent acceptance remain open.

[Complete release run](evidence/release-integration-preview-full-check/full-release-check.tar.xz) · [Artifact manifest](evidence/release-integration-preview-full-check/manifest.json)

## Full frozen guest rehearsal of the versioned preview

The v0.17.0 preview at `57a6f053087b26e554daf79c4617479dbc2022bc` completed the full
LegacySync campaign on the diagnostic guest's ext4 data volume. All
3,721 original products, 682 complete observations, six no-append cold
restarts and 16 lifecycle prefix recoveries matched. Two offline reviews
agreed on the latency result. The workload and 20 GiB storage reserve
came from the verified deployment kit.

| Frozen timed trial | Guest p95 | 65 ms gate |
| --- | ---: | --- |
| 2 objects, 8 events | 36.750 ms | Pass |
| 256 objects, 8 events | 99.702 ms | Miss |
| 2 objects, 128 events | 41.494 ms | Pass |
| 256 objects, 128 events | 90.967 ms | Miss |
| 256 objects, 8 events again | 79.859 ms | Miss |

The guest met the limit in 2 of five timed trials.
Production qualification requires a campaign on the intended host and
storage, including the device interruption checks.

[Guest campaign receipts](evidence/release-integration-preview-guest/manifest.json) · [Versioned kit](#frozen-deployment-workload-for-the-versioned-preview)

## Frozen guest rehearsal after storage cleanup

The exact v0.17.0 endpoint repeated all five trials on the same guest
ext4 volume and CPU placement after 2.69 GB of incomplete Git downloads
was removed. The frozen workload and 65 ms p95 target were identical.

| Frozen timed trial | Earlier guest p95 | Repeat guest p95 | Repeat gate |
| --- | ---: | ---: | --- |
| 2 objects, 8 events | 36.750 ms | 51.062 ms | Pass |
| 256 objects, 8 events | 99.702 ms | 92.991 ms | Miss |
| 2 objects, 128 events | 41.494 ms | 56.063 ms | Pass |
| 256 objects, 128 events | 90.967 ms | 76.336 ms | Miss |
| 256 objects, 8 events again | 79.859 ms | 77.099 ms | Miss |

The repeat passed two of five timed trials. It matched 3,721 original
products and 682 complete observations. Six fresh resident restarts
and 16 lifecycle prefix recoveries returned the exact reply and left
the Journal inventory intact. The saved-run review and a separate
recomputation from the compressed archive agreed.

In the first 256-object, eight-event trial, median preparation was
13.03 ms for the other 121 operations and 13.25 ms for the slowest
seven. The per-operation sum of commit with recovery and delivery
had medians of 52.92 ms and 85.66 ms for those groups. The
repeat still places most of the tail in publication and delivery on
this guest. Qualify the exact preview on the intended deployment host
and storage before choosing a performance change.

[Repeat guest campaign](evidence/release-integration-preview-guest-cleanup/guest-campaign.tar.xz) · [Artifact manifest](evidence/release-integration-preview-guest-cleanup/manifest.json)

## Persistent storage and the preview latency tail

The exact v0.17.0 resident endpoint repeated the frozen 256-object,
eight-event workload in the order ext4, tmpfs, tmpfs, ext4 on the
same guest and CPU placement. All four trials matched all 692
original products, all eight observations at every operation, and
the original response after a fresh restart with no append.

| Trial | Complete p95 (ms) | Samples over 65 ms | Preparation median (ms), other 121 / slowest 7 | Commit plus delivery median (ms), other 121 / slowest 7 |
| --- | ---: | ---: | ---: | ---: |
| 01-ext4 | 443.639 | 116 | 13.336 / 13.366 | 62.902 / 517.556 |
| 02-tmpfs | 39.390 | 0 | 12.323 / 13.642 | 23.072 / 26.635 |
| 03-tmpfs | 40.077 | 0 | 12.374 / 14.053 | 23.477 / 28.037 |
| 04-ext4 | 87.125 | 79 | 13.263 / 13.253 | 54.377 / 74.869 |

The commit and delivery column sums the two elapsed intervals for
each sample before computing the medians. Delivery includes the
frozen harness's response file and directory synchronization. The
first ext4 trial overlapped a filesystem metadata scan on the guest,
and its severe I/O tail describes that run. It remains in the table
for transparency. The second ext4 trial and both archived runs on
the same ext4 volume also missed the original target.
Between the second ext4 trial and its adjacent tmpfs trial, the
median per-operation difference was 31.539 ms for the complete
interval and 30.886 ms for commit plus delivery. Preparation differed
by 0.842 ms. These are medians of differences between matching
operation positions.

The memory-backed comparison replaces the backing for the Journal,
reply and benchmark work files. It retains the same native code,
calls, and byte comparisons. Tmpfs has no power-loss durability.
The experiment locates the elapsed difference and leaves individual
synchronization, queueing and scheduling costs unresolved. It
provides no intended-device latency or durability qualification.

[Storage comparison archive and verifier](evidence/release-integration-preview-storage-latency/manifest.json)

## Matched timing of both release builds

The originally selected candidate and the v0.17.0 preview ran the same
frozen 256-object, eight-event workload on the same guest. Each trial
used eight warmups, 128 measured operations, worker CPU 4 and controller
CPUs 6 and 7. Both native endpoints used the same locked runtime and
qualified measurement driver. The selected candidate bracketed the two
preview trials on ext4. The preview bracketed the selected candidate on
tmpfs.

| Trial | Backing | Build | Complete p95 (ms) | Prepare median (ms) | Commit plus delivery p95 (ms) |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | ext4 | Selected candidate | 86.945 | 13.353 | 73.781 |
| 2 | ext4 | v0.17.0 preview | 73.837 | 13.453 | 59.407 |
| 3 | ext4 | v0.17.0 preview | 80.116 | 13.409 | 66.667 |
| 4 | ext4 | Selected candidate | 82.567 | 13.382 | 69.144 |
| 5 | tmpfs | v0.17.0 preview | 38.662 | 12.413 | 25.672 |
| 6 | tmpfs | Selected candidate | 39.020 | 12.319 | 25.627 |
| 7 | tmpfs | Selected candidate | 38.059 | 12.095 | 25.016 |
| 8 | tmpfs | v0.17.0 preview | 38.401 | 12.166 | 25.262 |

The preview's ext4 p95 was 73.84–80.12 ms. The selected candidate's
was 82.57–86.95 ms. Both preview trials were faster than their adjacent
selected-candidate trials on ext4, and all four ext4 trials exceeded
65 ms. On tmpfs the corresponding ranges were 38.40–38.66 ms and
38.06–39.02 ms. The storage difference for each build was larger than
the difference between builds within either backing.

All 5,536 original products, 1,088
complete observations and 8 fresh-process
recoveries matched. This comparison uses the original preview. The later
archive compatibility correction has its own exact source and release check.
The comparison covers one representative workload on diagnostic storage.
Release qualification still requires all five frozen trials and
interruption recovery on the intended storage.

[Timing rows and reproduction](evidence/release-matched-version-performance/matched-version-performance.tar.xz) · [Manifest](evidence/release-matched-version-performance/manifest.json)

## Legacy commit profile lookup

A small Store patch reads the immutable semantic profile directly when
checking compatibility with a legacy genesis. The serializer emits
wire 0.8 exactly for the CommandIntents profile. The direct check
preserves the guard and its error order while removing construction of
the full module wire JSON.

Four matched in-memory runs exercised actual legacy commits with 256
seed entities. Each had eight warmups and 128 measured commits. All
544 operations produced byte-identical observations, bundles and
complete committed records. The variant passed all 38 tests in the
durable commands and strict bundle compatibility suites, including the
wire 0.8 refusal before publication in a legacy store.

| Run | Commit median (ms) | Commit p95 (ms) |
| --- | ---: | ---: |
| 01 baseline | 35.013 | 37.070 |
| 02 variant | 34.438 | 38.618 |
| 03 variant | 35.328 | 38.802 |
| 04 baseline | 36.423 | 40.333 |

The median fell 0.575 and 1.096 ms in the two run orders. The p95
rose 1.548 ms in one order and fell 1.531 ms in the other.

The frozen resident deployment workload uses a v2 genesis and bypasses
this guard. In the matched tmpfs control all 2,810 original products,
548 complete observations and six fresh no-append restarts matched.
The intended-host 65 ms timing and physical recovery checks still
apply to the frozen preview.

[Store patch](evidence/release-legacy-commit-profile/legacy-commit-profile.patch) · [Reproduction archive](evidence/release-legacy-commit-profile/legacy-profile.tar.xz) · [Artifact manifest](evidence/release-legacy-commit-profile/manifest.json)

## Reusing the v2 candidate during commit

The experimental patch keeps the normalized candidate from the initial
v2 transition check and supplies that exact value to authorization. Both
sites use the same immutable input bundle. The existing authorization
and bundle validation steps still run. The patch removes a second
candidate memo lookup and its exact content comparison.

The two endpoints were rebuilt in one workspace with the locked Rust
toolchain and runtime. Only the Store and engine library artifact
digests differ. The frozen smoke and 256-object, eight-event workload
matched all 2,810 original products, 548 complete observations and six
fresh-process recoveries. The variant passed 82 existing tests in the
durable commands, Session protocol, strict bundle compatibility and
strict bundle evidence suites. One fixture maintenance test was ignored.

| Trial order | Build | Commit median (ms) | Complete p95 (ms) |
| ---: | --- | ---: | ---: |
| 3 | baseline | 23.001 | 40.402 |
| 4 | variant | 22.930 | 39.592 |
| 5 | variant | 22.790 | 39.750 |
| 6 | baseline | 27.344 | 49.234 |

The last baseline's commit median rose 4.34 ms. That drift limits the
precision of this comparison. The runs used tmpfs to expose CPU-side
work. The frozen preview's 65 ms release criterion remains tied to the
intended deployment filesystem and device.

[Store patch](evidence/release-v2-commit-candidate/v2-commit-candidate.patch) · [Reproduction archive](evidence/release-v2-commit-candidate/v2-commit-candidate.tar.xz) · [Artifact manifest](evidence/release-v2-commit-candidate/manifest.json)

## Compiler correspondence for the packaged preview

The ordinary release build reproduced the published v0.17.0 preview executable byte for byte.
Adding intermediate-representation output to the linking build changed
the executable in both instrumented attempts. The successful build kept
the original compiler output flags. Its recorded Core and Store invocations
were replayed separately to capture the intermediate representations.
The table counts complete function bodies that match the original audited
excerpts.

| Checked scope | Host release build | Linux musl package build |
| --- | ---: | ---: |
| Module admission | 8/8 | 8/8 |
| Action ordering | 2/2 | 2/2 |
| History replay and reports | 12/14 | 12/14 |

The two replay report bodies have a different lowering for the checked
counter. The [replay counter check](#replay-counter-correspondence) relates
both compiled bodies to the earlier audited capture.

Fresh Lean checks confirmed ten scoped admission statements and four
statements about the prefix model. The seven original action-order cases
matched byte for byte with the preview's deployment libraries. Whole-source
P1–P8, intended-host qualification and independent acceptance remain open.

[Compiler excerpts and verification](evidence/release-integration-preview-correspondence/manifest.json)

## Replay counter correspondence

The release compiler emits ordinary addition at four increments in
`replay_data` and `replay_behavior_with`. The archived compiler output
emits a checked addition at those sites. After combining each checked
addition with its success block, the checker compares every reachable
instruction and edge, including cleanup targets, under a one-to-one
renaming of compiler locals and block labels. It matches 1,482 reachable
blocks across the two report drivers.

The counter starts at zero. Each increment consumes one position from
the inclusive iterator, and the same position cannot contribute twice.
The iterator yields at most the difference between the two positions,
which fits in `u64`. Six Lean statements and four boundary examples check
this arithmetic. The data-flow check binds that argument to the compiled
iterator and counter. The interval iterator and its callback match the
earlier capture exactly. The argument uses the ordinary Rust semantics
of the range and iterator adapters and the two forms of addition.

All fourteen earlier replay functions are now related to the packaged
preview within this audited scope. Full P7 still needs the actual backend,
archive, policy and evaluator premises, and P8 still needs whole-operation
composition across the remaining obligations.

[Replay counter evidence](evidence/release-integration-preview-replay-counter/manifest.json)

## Replay dependency correspondence for the packaged preview

The v0.17.0 capture accounts for all 117 entries across the twelve
previously checked replay evidence packages. Of these, 102 match
byte for byte and one differs only in compiler source coordinates.
Nine entries reuse the proved replay counter correspondence. Four
entries use the bounded-arithmetic comparison below, and the remaining
action-record entry matches the separately checked corrected route.

The compiled command-page subtraction is reached only once the requested
positions are ordered and the two reconstructed endpoints compare equal
to the request. The compiler check includes the position comparison in
the actual history-reference equality routine. The compiled historical
state lookup reaches its successor calculation only when the requested
position is strictly below the captured head, including the missing-record
diagnostic. Lean checked the subtraction and successor bounds. Reference
index replay uses the same finite-iterator argument as the replay
counter proof. The checker relates every reachable block in the three
compiled routines under these arithmetic rules.

This validates the twelve archived packages against the packaged preview
within their stated scope. Full P7 still needs the whole-source relation
for backend reads, semantic evaluation and the remaining model premises.

[Replay dependency evidence](evidence/release-integration-preview-replay-dependencies/manifest.json)

## Full guest rehearsal of the corrected preview

The corrected endpoint ran the five frozen LegacySync trials on guest
ext4, with eight warmups and 128 measured operations per trial. The
complete offline review checked 3,721 original
products, 682 full observations,
6 resident restarts and
16 lifecycle prefix restarts.

| Frozen trial | Guest p95 (ms) | 65 ms gate |
| --- | ---: | --- |
| 2 objects, 8 events | 36.581 | Pass |
| 256 objects, 8 events | 100.998 | Miss |
| 2 objects, 128 events | 32.281 | Pass |
| 256 objects, 128 events | 86.200 | Miss |
| 256 objects, 8 events again | 84.130 | Miss |

The saved timing and device review checked 11 native recovery
rehearsals against the same captured guest profile. It rejected the
original preview package, a different expected worker CPU, and device
evidence from a different recorded deployment. The result is a release
hold. The intended-host campaign and physical interruption review
remain open.

[Guest timing rows and recovery receipts](evidence/release-legacy-source-relocation/guest-rehearsal.tar.xz) · [Manifest](evidence/release-legacy-source-relocation/manifest.json)

## Latency remaining after decode and preparation

The retained guest rows still miss the 65 ms p95 target in all
three large trials after subtracting their entire measured decode
and preparation time. The table applies that subtraction to each
operation before recomputing p95.

| Guest trial | Complete p95 (ms) | Remaining p95 (ms) |
| --- | ---: | ---: |
| 256 objects, 8 events | 100.998 | 85.131 |
| 256 objects, 128 events | 86.200 | 72.389 |
| 256 objects, 8 events again | 84.130 | 68.016 |

Holding the other recorded phases fixed, a uniform reduction in
commit plus delivery would need to be about 41%, 30% and 27%
respectively in these traces. This measures the size of the gap on
that guest. Prior matched runs found a materially smaller p95 on
tmpfs, which gives the intended-host measurement priority over
another semantic rewrite.

[Recorded calculation and reproduction](evidence/release-corrected-latency-and-test/manifest.json) · [Matched storage evidence](#persistent-storage-and-the-preview-latency-tail)

## Synchronous storage on the corrected preview

The exact corrected resident endpoint ran the 256-object frozen workload
with eight and 128 prior events on guest ext4. Each case had an
untraced and a traced run with the same worker and controller placement.
The four runs matched 3,008 frozen products, 544 complete observations
and four fresh-process recoveries without an append.

| Prior events | Untraced complete p95 (ms) | Traced complete p95 (ms) | Six syncs median in the other 121 / slowest seven (ms) | Commit outside its four syncs median in the other 121 / slowest seven (ms) |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 101.835 | 90.471 | 21.859 / 44.422 | 31.059 / 31.394 |
| 128 | 90.685 | 100.876 | 22.716 / 57.508 | 31.112 / 31.588 |

The traced operation calls synchronize the recovery support, the
transition and the response. File and directory synchronization
account for two calls in each of these three paths. The trace
separately confirms the audit calls between measured operations.
The median time spent in the six measured sync calls rose by
22.563 and 34.792 ms among the slowest samples. The corresponding
median for the rest of the commit interval rose by less than half
a millisecond in both runs.

Removing the entire measured decode and preparation intervals
from each untraced row leaves p95 values of
88.564 and 77.204 ms.
In the traced 128-event run, decode, preparation and the six recorded
synchronization calls alone give 66.582 ms p95.
These calculations describe the recorded rows. The trace supports the
within-run attribution, while untraced runs measure the complete
latency. The five-trial threshold and interruption recovery still
need qualification on the intended device.

[Timing rows, traces and reproduction](evidence/release-corrected-sync-latency/corrected-sync-latency.tar.xz) · [Manifest](evidence/release-corrected-sync-latency/manifest.json)

## Full canonical check of the corrected preview

One invocation of the canonical release check passed all 13
quality gates and five release stages on the corrected source.
The workspace check passed 1,799 tests.
The separate consumer check passed 143
tests. The test harness ran serially. All four distribution files
matched the published corrected package byte for byte.

[Full command log and package verification](evidence/release-corrected-canonical-check/manifest.json) · [Earlier CLI timing diagnosis](evidence/release-corrected-latency-and-test/manifest.json)

## Review the corrected preview and deployment

Download the four archives, manifest, and reviewer in the same evidence
directory. Start the offline review with Python 3.11 or later.

```sh
python3 -B review-release.py
```

Supply `--dist` to compare a separately built or extracted package.
For a completed qualification, add the saved resident, lifecycle and
separately captured deployment profile, plus the saved interruption
cases when available.

```sh
python3 -B review-release.py --dist /path/to/dist \
  --deployment /path/to/resident /path/to/lifecycle /path/to/expected-deployment.json \
  --device-evidence /path/to/device-cases
```

Exit 2 returns verified evidence with the release on hold. Exit 1
identifies a failed evidence check. The review reports whether the
latency and interruption results are ready for independent deployment
review. Full source correspondence and independent sign-off remain
release requirements.

[Offline reviewer](evidence/release-legacy-source-relocation/review-release.py) · [Release evidence](evidence/release-legacy-source-relocation/manifest.json)

## Finish the production release

Run deployment qualification on the read-recovery preview
`955b86227d2c04a648a508381511807786dc9631`. Its kit passed the exact smoke
and restart check and retains LegacySync, the original observations and
the 65 ms p95 gate.
[Qualification kit](evidence/release-read-recovery-deployment/qualification-kit.tar.xz) · [Device capture kit](evidence/release-read-recovery-device-review/device-capture-kit.tar.xz) · [Legacy source correction](release-prefix-replay.md#historical-replay-after-a-legacy-source-relocation)

| Open item | Evidence required to close it |
| --- | --- |
| Source correspondence | Close P1–P8 on the same shipped tree with the complete language and compatibility coverage and discriminating controls specified in the contract. The acceptance matrix links directly to the checks already reproduced. [Correspondence requirements](contracts/correspondence.md) · [Acceptance matrix](release-acceptance.md) |
| Deployment qualification | Run the five frozen trials on the intended host and storage. Each p95 must be at most 65 ms with the original products and recovery results intact. Qualify interrupted publication on that storage and record the independently expected origin and head. [Qualification kit](evidence/release-read-recovery-deployment/qualification-kit.tar.xz) · [Device procedure](release-journal-publication.md#evidence-from-the-deployment-device) · [Deployment runbook](../../docs/production.md) |
| Independent acceptance | Reproduce the final shipped tree, exact results, closed proofs and deployment evidence. Record acceptance against that tree. [Acceptance matrix](release-acceptance.md) · [Task ledger](tasks.md) |

Start with the read-recovery preview and the designated host and ext4 test
volume. Follow the [deployment commands](evidence/release-read-recovery-deployment/DEPLOYMENT.md). Retain the
captured environment, the complete campaign directory and its exit
status. Exit 0 means the five latency trials and the original product
and restart checks passed. Exit 2 retains a valid latency miss for
diagnosis. Exit 1 requires fixing the reported environment or stage
before using the result. If the campaign meets 65 ms p95 in every
trial, carry the same build into the storage interruption checks
and independent review. Use any confirmed miss to choose the smallest
necessary change and rerun qualification against the resulting tree.
[Qualification kit](evidence/release-read-recovery-deployment/qualification-kit.tar.xz)

The [current combined review](evidence/release-read-recovery-review/README.md) checks the exact package
and saved deployment evidence together. The
[release acceptance matrix](release-acceptance.md) records the remaining
release obligations.

The task ledger has 15 complete and 37 open rows. Several rows track the
same obligation from implementation, proof and acceptance. The locked
build and controlled guest campaigns already have reproducible evidence.

The [machine-readable summary](evidence/release-candidate-reproduction/measurement-summary.json)
and [offline verifier](evidence/release-candidate-reproduction/verify_packet.py)
retain the original and new latency results and bind the frozen products,
package identity and recovery receipts to this candidate.

## Full guest rehearsal of the read-recovery preview

The exact endpoint for `955b86227d2c04a648a508381511807786dc9631` ran the five frozen
LegacySync trials on the same guest ext4 mount, `/data`. Each trial
kept the eight warmups, 128 timed operations, file and directory
synchronization and original delivery. A second receipt pass checked all
3,721 frozen products and 682
complete observations. All 6 fresh-process
recoveries, including smoke, preserved the original response and Journal.

| Objects | Prior events | p50 | p95 |
| ---: | ---: | ---: | ---: |
| 2 | 8 | 23.09 ms | 44.55 ms |
| 256 | 8 | 62.31 ms | 82.57 ms |
| 2 | 128 | 21.94 ms | 34.68 ms |
| 256 | 128 | 62.11 ms | 83.64 ms |
| 256 | 8 | 58.89 ms | 79.00 ms |

**2 of 5 trials met 65 ms p95.** This diagnostic used a 10 GiB
free-space floor so it could run on the guest. The deployment kit keeps its
20 GiB floor. The campaign did not interrupt the storage device. The
intended deployment qualification and device results remain open.

[Summary](evidence/release-read-recovery-closeout/guest-summary.json) · [Samples and reproduction files](evidence/release-read-recovery-closeout/guest-latency.tar.xz) · [Checksums](evidence/release-read-recovery-closeout/SHA256SUMS)

## Matched guest ext4 volumes on the read-recovery preview

The same release endpoint and worker CPU ran both frozen 256-object
workloads once on each of two ext4 volumes in the guest. The
eight-event case used the data volume first. The 128-event case used
the system volume first. Each run kept its eight warmups, 128 timed
operations, synchronous publication and delivery. The runs matched
3,008 original products and recovered the original response in four
fresh processes without an append.

| Prior events | Guest ext4 mount | p50 | p95 | Operations above 65 ms |
| ---: | --- | ---: | ---: | ---: |
| 8 | `/data` | 59.00 ms | 79.91 ms | 36 |
| 8 | `/` | 96.89 ms | 146.60 ms | 127 |
| 128 | `/` | 95.91 ms | 139.90 ms | 126 |
| 128 | `/data` | 58.43 ms | 73.30 ms | 30 |

The following entries are medians of differences between matching
operation positions. Positive values indicate more elapsed time on the
system volume. The complete interval contains the measured phases.

| Prior events | Complete | Preparation | Commit plus delivery |
| ---: | ---: | ---: | ---: |
| 8 | 35.36 ms | -0.26 ms | 35.13 ms |
| 128 | 35.45 ms | -0.05 ms | 35.82 ms |

In the earlier full guest campaign, subtracting each operation's entire
measured preparation interval and recomputing p95 still left the three
large trials above 65 ms.

| Prior events | Recorded p95 | p95 excluding measured preparation |
| ---: | ---: | ---: |
| 8 | 82.57 ms | 69.25 ms |
| 128 | 83.64 ms | 70.52 ms |
| 8 | 79.00 ms | 65.58 ms |

These are diagnostic measurements of this guest, with one run for each
volume and history pair. The comparison leaves open the separate impact
of filesystem load and underlying device scheduling. The intended-host
campaign remains the production latency gate.

[Measured summary](evidence/release-read-recovery-ext4-pair/summary.json) · [Raw samples and reproduction archive](evidence/release-read-recovery-ext4-pair/ext4-pair.tar.xz) · [Checksums](evidence/release-read-recovery-ext4-pair/SHA256SUMS)

## Synchronization on the read-recovery preview

The exact release endpoint completed both frozen 256-object workloads
on guest ext4 with the worker on CPU 4 and the controllers on CPUs 6
and 7. The four trials matched all 3,008 frozen products, 544 complete
observations and four fresh-process recoveries without an append.

| Prior events | Untraced p95 (ms) | Traced p95 (ms) | Six syncs median in the other 121 / slowest seven (ms) | Commit outside its syncs median in the other 121 / slowest seven (ms) |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 82.31 | 89.88 | 19.71 / 44.23 | 31.36 / 31.74 |
| 128 | 79.38 | 93.14 | 20.56 / 49.14 | 30.48 / 31.00 |

Within each traced trial the slowest operations waited longer in both the
four Journal syncs and the two response syncs. The transition file and
response file syncs accounted for the largest median increases. The
support, transition and response document sizes each varied by less than
half a percent across the measured operations. Their separate file and
directory syncs occurred in the expected order. The audit reread between
operations had its own two syncs outside the measured interval.

| Observed category subtracted from each traced timing row | Remaining p95 with eight prior events (ms) | With 128 prior events (ms) |
| --- | ---: | ---: |
| Support file and directory | 78.53 | 83.44 |
| Transition file and directory | 75.77 | 81.00 |
| Response file and directory | 76.05 | 82.23 |
| All four Journal syncs | 63.39 | 70.79 |
| All six syncs | 52.12 | 50.13 |

These subtractions rank the measured elapsed times. They do not predict
the timings or durability of a different write protocol. The elapsed
sync time includes scheduling and storage delays in this guest. The
five frozen trials and the interruption run on the intended device
remain the production gates.
[Timing and replay packet](evidence/release-read-recovery-sync-timing/sync-timing.tar.xz) · [Measured summary](evidence/release-read-recovery-sync-timing/summary.json)
