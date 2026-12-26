# Core release handoff

Production acceptance remains **hold**. The qualification preview is
available as a GitHub draft for testing through the Python binding.
The target remains **p95 ≤ 65 ms in each of the five frozen trials**.

## Exact release subject

- Source: `955b86227d2c04a648a508381511807786dc9631`.
- Tree: `ff8b5e69251ffc5ff1ff109e066347286261b53f`.
- CLI SHA-256: `6d545cbb6c5bc5747c3c10efac779c19718b93b07304bec1af33d943145174bd`.
- Resident endpoint SHA-256: `e7720556aa5da8a9cca5328ffea73df061cc24afbc9337f3b492dadd9acf9d1f`.

The exact package passed 13 canonical quality gates and four packaging checks.
Its independent package rebuild matched all four artifacts. These results are
already retained in [release acceptance](release-acceptance.md).

## Completed during the maintenance pass

The pending observation reproduction finished successfully. The packet now has
a summary, checksums and instructions. It records 150 exact generated responses,
300 replayed records, exact restoration on both native builds, 783 ordered
comparisons per build and 27 current compiler-path claims with their premises.
[Completed verification](evidence/release-read-recovery-observations/README.md).

The acceptance page now links these results without closing P6 or P7.
No product source, release target or final acceptance requirement changed.

## Python package for the deployment handoff

The Behavior `0.16.0rc1` qualification draft contains the installable
CPython 3.13+ wheel for x86-64 Linux, `DH-QUALIFICATION.md`, and the frozen
Core qualification kit. The wheel is built from Behavior revision
`5b71b57fa0a4e1c56ed6dbe8f430d3f27abc40f5` with the exact Core revision listed above.
Its SHA-256 is `b9f1cb672845e47d40c820ea89f71358108d8bb1cc5237606cd74bd7f471db0b`.
[Behavior qualification draft](https://github.com/kallistoteles/behavior-ir/releases/tag/untagged-f5fcdde12a39cd8d0baa) ·
[Binding source](https://github.com/kallistoteles/behavior-ir/commit/5b71b57fa0a4e1c56ed6dbe8f430d3f27abc40f5).

The complete Behavior release check passed on this revision. It ran 329
Rust tests, 763 Python tests, 39 Purchase Approval conformance checks, and
61 full WorkQueue checks. The WorkQueue quick gate passed in 13.11 seconds
against its 35-second budget. The installed package passed 49 equivalence
tests, and a fresh consumer reverified the Safety bundle. Two builds of
the same revision matched, and a separate GitHub checkout using the
downloaded Core assets reproduced the wheel. All seven draft files were
downloaded and matched their expected bytes.
[Complete release receipt](evidence/release-read-recovery-safety-coverage/behavior-release-check.json).

The host project can use this package to measure the complete operation
through the binding. Use the attached ext4 kit for the separate frozen
Core acceptance trials on the same intended host. Both campaigns remain
pending.

The Core kit's 29 Nix store paths were fetched from the public Nix cache
into an empty local store. All seven native runtime files and the pinned
audit Python matched the frozen digests. The endpoint loader resolved
all six expected dependencies using only that copy, and its audit Python
started. [Runtime setup verification](evidence/release-read-recovery-deployment/runtime-cache-verification.json).

On the test host, run the runtime setup commands in `DEPLOYMENT.md`. To
check the endpoint and pinned runtime without starting the timing
campaign, run the following from the extracted kit.

```bash
python3 -B -c 'from qualify import verify_endpoint; verify_endpoint()'
```

## Bounded Safety transition coverage on the pinned Core

Behavior revision `5b71b57fa0a4e1c56ed6dbe8f430d3f27abc40f5` ran the complete finite lifecycle
test against this Core preview. It enumerated 3,924 typed states, found
1,904 sources satisfying the modeled property, attempted 38,006
transitions and committed 30,218. No accepted transition violated the
checked property. The coverage file matches the archived stable result
byte for byte. An independent counting model matched the totals and all
twelve per-action commit counts.
[Coverage and checkers](evidence/release-read-recovery-safety-coverage/README.md).

The same Behavior revision passed the separate wheel packaging steps
from an isolated Python environment. The exact installed wheel also
passed the mandatory Safety proof gate with 24 Rust preflight tests,
five reference certificates under their documented assumptions and six
Core/Safety comparison cases.
[Installed Safety gate receipt](evidence/release-read-recovery-safety-coverage/installed-safety-gate.json).
The same revision completed 82 exact-model membership proofs with
1,312 audited theorem roots. The complete model identities, policies
and proof obligations match the archived case inventory. All 16 release
script tests passed, including the 506 report comparison after
normalizing its four specified release metadata fields.
[Membership and script verification](evidence/release-read-recovery-safety-coverage/membership-proof-verification.json).
The complete Core correspondence and deployment acceptance remain open.

## Remaining work and its prerequisites

| Work | Prerequisite | Completion evidence |
| --- | --- | --- |
| Close the full P1–P8 correspondence | Dedicated implementation/proof review of the exact candidate | Each full root and its native premises discharged under the [correspondence contract](contracts/correspondence.md). Scoped tests and selected compiler bodies alone do not close a root. |
| Qualify latency on the intended deployment | The actual host and ext4 volume must be identified | Five frozen complete-operation trials, each p95 ≤ 65 ms, plus required lifecycle results using the [deployment procedure](evidence/release-read-recovery-deployment/DEPLOYMENT.md). |
| Qualify interruption and recovery | The intended device and explicit authorization for physical interruption | Required creation, action and migration cases with native captures and exact recovered outcomes under the [device procedure](evidence/release-read-recovery-device-review/DEVICE-REVIEW.md). |
| Final independent acceptance | Completed correspondence and deployment evidence for the same source and host | Independent reproduction and signed-off acceptance using the [combined review](evidence/release-read-recovery-review/README.md), before merge/tag. |

The intended deployment host/device has not been established in this work.
Guest measurements passed 2 of 5 trials. They do not establish deployment
acceptance. The latest storage measurements locate much of the guest latency
tail in persistent commit and delivery. A new performance change should follow
measurement on the intended host. [Current acceptance and timing evidence](release-acceptance.md#remaining-work-for-release).

## Deployment and review preparation

1. Gather the intended host, filesystem and device details, retaining them
   separately from the qualification kit as the deployment procedure requires.
2. Arrange an independent final reviewer and agree which exact source and
   evidence they will reproduce.
3. Check newly supplied receipts against the existing combined reviewer.
   A hold result is expected while the required evidence is absent.

These tasks have explicit inputs and outcomes. Repeated guest benchmarks,
full rebuilds of unchanged source and additional unscoped proof experiments
are unnecessary for this handoff. Any resumption should start with the
[remaining root table](release-acceptance.md#correspondence-remaining-on-the-shipped-preview)
and the prerequisites above.
