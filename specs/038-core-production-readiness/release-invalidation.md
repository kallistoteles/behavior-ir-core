# Invalidation costs on the frozen Core candidate

The optimized Core, Store and engine libraries come from candidate
`42003d56d72d38ef83177634b52a956372626cd4`. The external probe used the
existing LD8 program and analysis wrapper. It preloaded the frozen histories
in Linux Journal and compared each proposed invocation and complete commit
bundle with a cold InMemory reference at the same full history identity.

Each cell ran 12 rounds of nine invocations. The program change kept the
schema and profile fixed. The profile change switched to the supported legacy
profile with the same schema. The backend-borrow case used `Store::backend_mut`
and then reestablished the basis from the current input. The probe also
checked that a `stop` request was refused by the original fixture condition
and allowed by the alternate program at the same head. Both invocations were read-only.

Medians are in milliseconds. Each column times the invocation through return
of its record and bundle. Evidence encoding, reference comparison, durable
publication and response delivery are outside this interval.

| Objects | Initial events | Warm | New program | New profile | After mutable backend borrow | Warm again |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 0.45 | 0.82 | 0.80 | 1.34 | 0.47 |
| 2 | 128 | 0.47 | 0.84 | 0.84 | 1.38 | 0.49 |
| 256 | 8 | 6.33 | 29.82 | 29.72 | 45.97 | 6.74 |
| 256 | 128 | 6.35 | 30.55 | 30.61 | 46.14 | 6.58 |

Every first invocation after a change made two calls to enumerate entity
membership, one for each entity type. Every subsequent warm invocation made
zero. At 256 objects each program or profile change added about 24 ms to the
median invocation in these cases. The next invocation reused the newly
established basis. The small differences across the two history lengths are
observations for this workload.

The audit matched 432 measured invocation receipts and independently
verified the original invocation and bundle against the frozen qualification
products in all four cells. All 280 Journal files matched the frozen originals
before and after the probes. Four controls changed a scan count, a bundle
parent or the Journal inventory and were rejected. The separate `Store::open`
measurements in the raw data use the retained backend handle and show one
observation per cell.

The runner used CPU 4 on guest ext4. The resident 65 ms p95 requirement
covers a complete durable operation in the frozen acceptance campaign.
Production-host qualification and full P1–P8 correspondence remain open.
[Release decision](release-candidate.md)

## Replay the evidence

Verify the archive against the manifest and extract it into a new directory.
The Python audit checks the retained evidence against the archived original
product manifests and first committed observation from each cell. The
raw Journal files were checked against those manifests before publishing.

```sh
python3 -B audit.py . --controls
```

The packet includes the probe, controller, build command and runtime pins.
The original execution used the optimized Stage 720 libraries and the
Stage 722 driver inputs named in the build. [Evidence manifest](evidence/release-invalidation/invalidation-evidence.json) · [Replay archive](evidence/release-invalidation/invalidation-evidence.tar.xz)
