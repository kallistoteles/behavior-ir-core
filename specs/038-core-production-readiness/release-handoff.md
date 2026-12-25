# Core release handoff

The production goal remains paused. This maintenance pass records completed
verification and prepares the next work. Production acceptance remains **hold**.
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

## Small tasks suitable while implementation is paused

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
