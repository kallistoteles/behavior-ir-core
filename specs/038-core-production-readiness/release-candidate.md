# Core release candidate assessment

**The complete guest rerun missed the 65 ms p95 criterion. 4 of 5 measured cases passed. The full production contract remains open.**

The review candidate is source commit `42003d56d72d38ef83177634b52a956372626cd4` and tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010`. The quality, compatibility, package, recovery
and latency evidence below refers to this candidate. [Source patch and qualification](status-720-archive-release-qualification.md)

## Resident performance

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

- All 13 canonical gates passed. The workspace passed 1,797 tests, and the
  external consumer passed 143. The public record comparison reproduced all
  5,132 original results. [Quality and compatibility](status-720-archive-release-qualification.md)
- Journal recovery passed nine process tests and 28 integration tests,
  including 72 forced worker exits and four injected error returns. Sixteen
  further process restarts reproduced the original response and preserved each
  journal. The longest of those restarts took 15.973 seconds. [Lifecycle and recovery](status-722-archive-lifecycle.md)
- Two independent builds produced byte-identical static Linux x86-64 packages.
  The checksums were rechecked, and `engine-info` reported the versions in
  the release manifest. All ten packaged conformance cases passed in the
  original qualification. [Package manifest](evidence/archive-release-qualification720/release-manifest.json) · [Checksums](evidence/archive-release-qualification720/SHA256SUMS)

## Production release criteria still open

- Complete P1–P8 correspondence on the shipped Rust tree, including exact
  semantics across the supported language, verified reuse, Session authority,
  storage publication, observation delivery and origin-to-head replay. The
  later record-validation proof trial has a separate exact source tree.
  [Correspondence requirements](contracts/correspondence.md) · [Record trial](status-725-current-record-projection.md)
- Durability qualification on the intended filesystem and physical storage
  stack under its claimed interruption model, plus a complete latency and
  recovery run on the intended deployment configuration. The Linux adapter
  is embedded through the Rust facade with the host's independently expected
  origin and head. [Deployment runbook](../../docs/production.md)
- Independent qualification of the final production tree once the open
  correspondence and deployment requirements are satisfied. [Task ledger](tasks.md)

The [machine-readable summary](evidence/release-candidate-reproduction/measurement-summary.json)
and [offline verifier](evidence/release-candidate-reproduction/verify_packet.py)
retain the original and new latency results and bind the frozen products,
package identity and recovery receipts to this candidate.
