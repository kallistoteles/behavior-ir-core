# Stage 197 — Migration recovery across incomplete ext4 writes

The PR 46 Core and Store libraries recovered the exact original migration result under both existing journal formats. Each case started from a 256-object state and an eight-event history. The migration added one field to each of 128 parents, preserved the children and their references, and changed the schema. An in-memory execution established the expected response, transition, target state and history independently of the Journal. V2 used the existing `none` evidence policy. [Reproduction archive](evidence/migration-cut197/archive-index.json)

| Crash-image test | Legacy | V2 | Recovery result |
| --- | ---: | ---: | --- |
| Prefix with neither support nor event | 16 | 16 | Refused the absent operation ID and preserved the original parent. |
| Prefix with support and without event | 16 | 16 | Established the original parent, retried once and delivered the exact response. |
| Prefix with accepted event and support | 2 | 2 | Established the migrated history and delivered the exact response without appending. |
| Incomplete ordinary writes before a flush | 48 | 48 | Recovered the same history and result as the preceding completed boundary. |

Each incomplete-write case kept the previous completed boundary. In each following group of ordinary writes, the test replayed every single write alone and every group with one write omitted, before allowing the next flush or FUA completion. The independently built upstream replayer matched all 164 full-image digests. The auditor also recomputed the two support bindings and event identities from the retained canonical bytes. [Independent audit](evidence/migration-cut197/audit.json) · [Kernel ordering model](https://docs.kernel.org/admin-guide/device-mapper/log-writes.html)

In each format, a fresh process rejected missing support, an invalid support binding, and the absence of the migration in its trusted replay inputs. The accepted event and prior history remained intact in these controls. The original harness hit the migration admission error conversion at compile time. Its first legacy execution used a Wire 0.8 module and received the existing v2-genesis requirement. The successful legacy case uses the supported Legacy profile. The archive retains both failures. [Captured inputs and failures](evidence/migration-cut197/archive-index.json)

These tests extend Stage 196 from an action to schema-changing migrations and vary the surviving writes within the logged groups. The scope is Linux 6.18.55, ext4 `data=ordered`, two concrete workloads and an honest completed-barrier model. Actual deployment-device power-loss tests, signed-policy migration coverage, full P5 correspondence and the ext4 latency gate remain open. [Action recovery result](status-196-ext4-block-cut-recovery.md) · [Readiness ledger](readiness.md)
