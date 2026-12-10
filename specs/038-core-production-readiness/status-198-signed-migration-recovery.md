# Stage 198 — Signed migration recovery at ext4 write cuts

The PR 46 Core and Store libraries recovered the exact approved schema migration from 34 recorded ext4 block prefixes and 48 incomplete-write images. The starting state had 256 objects and an eight-event history. The migration added one field to each of 128 parents. The v2 migration policy required Ed25519 authorization and bound the requested commit time. The fixture used its own public test key and checked the original response, 256 target objects, complete event, evidence, context and history against the independent in-memory execution. [Inputs, traces and results](evidence/signed-migration198/archive-index.json)

| Image state | Images | Session outcome |
| --- | ---: | --- |
| Neither support nor event present | 40 | Recovery refused the absent ID and preserved the original parent. |
| Support present, event absent | 40 | Recovery established the original parent, authenticated the approval and committed the exact migration once. |
| Support and event present | 2 | Recovery established the migrated history and delivered the original result without appending. |

Every successful recovery delivered the exact response and handed off a ready Session for the exact target and migrated history. The in-memory reference refused a write that omitted context and a write that supplied context without the required evidence. On reconstructed disks the native checks refused a changed signature before and after acceptance, a mismatched context before acceptance, a different valid approval substituted after acceptance, missing support, and a missing archived migration. The tests recomputed the support checksum in the signature, context and approval mutation cases. The original published event remained intact. [Independent outcome and identity audit](evidence/signed-migration198/audit.json)

OpenSSL verified the original approval and the separately valid alternate approval and rejected independently modified signatures. The audit recomputed the candidate, authorization, context, support and event identities from the captured documents. The kernel documentation's linked userspace replayer reproduced all 82 disk-image digests. Incomplete writes were chosen from each group before its next recorded barrier. [Kernel logging and ordering model](https://docs.kernel.org/admin-guide/device-mapper/log-writes.html) · [Pinned image replayer](https://github.com/josefbacik/log-writes/tree/7b70d8a6863c5de30933d42a7672d35d01d2dc6c)

The first harness build tried to access a private candidate field. The first run encountered the context check before the missing-evidence check. The final harness uses the public candidate accessor and checks both refusals separately. The archive retains the failures. [Reproduction archive](evidence/signed-migration198/archive-index.json)

This covers one required-authorization policy without verifier or waiver attachments, on Linux 6.18.55 and ext4 `data=ordered`. Deployment-device power-loss qualification, full P5 correspondence, the broader policy matrix and the complete latency target remain open. [Readiness ledger](readiness.md)
