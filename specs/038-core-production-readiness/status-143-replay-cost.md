# The remaining replay and encoding costs

The traced ext4 endpoint spent 105.0 and 113.8 ms on the two complete actions. Subtracting the measured support, event, and reply sync intervals from each observed action leaves 84.4 and 79.5 ms respectively. The remainder is elapsed time, including other I/O and waits. The arithmetic shows why removing just the measured sync time would leave both observed actions above 50 ms. [Ext4 trace and timings](status-142-ext4-publication.md)

The codec probe used the exact 256-object finish and activate records. Each component ran in seven rotated rounds of eight iterations with exact-result checks. Times below are medians, in milliseconds. Components overlap and cannot be added together. [Probe source](inputs/endpoint143/probe.rs) · [Measurements](evidence/endpoint143/measurements.json)

| Component | Finish | Activate |
| --- | ---: | ---: |
| Encode the admitted module | 0.39 | 0.33 |
| Encode the decision | 0.69 | 0.61 |
| Strictly decode the decision's JSON value | 1.44 | 1.28 |
| Decode and validate the closed decision | 3.42 | 3.05 |
| Reproduce the decision with a retained evaluation | 2.82 | 2.55 |
| Encode the original invocation reply | 0.62 | 0.56 |
| Check reply reconstruction with a retained evaluation | 8.04 | 6.91 |
| Replay the invocation from its original text | 17.38 | 15.36 |

The live reply check already uses the 6.9–8.0 ms retained path. A faster implementation has to beat that path while preserving closed records, detached diagnostics, exact parent and request checks, and ordinary historical replay.

## Candidate source change

The staged `record.rs` patch removes two repetitions. The replay entry points already pass a strict immutable value into profile validation. The current-profile check can validate that value directly. For borrowed input the existing strict-value guard still runs, and text input still runs the original strict decoder. Text that already decoded successfully preserves its finite shape and canonical numeric domain when serialized and decoded again with the pinned codec.

The invocation caller also checked the same retained evaluation against the same immutable module, request, and parent twice. The candidate performs that match once. An invocation miss still selects ordinary replay, while the existing prepared Store entry points still evaluate at their checked parent on a miss. Complete result comparison and all original backend calls remain in their existing roles. [Source patch](inputs/endpoint143/replay-candidate.patch) · [Source fingerprint](evidence/endpoint143/replay-candidate.json)

The patch applied cleanly to the pinned source and passed the formatter check. Its native behavior and cost are still unmeasured. To free space for the probe, 105 closed duplicate payloads were retired after byte-for-byte comparison with their retained originals. The original copies, lock inodes, timing records, fault artifacts, and restoration information were retained. [Payload custody](evidence/endpoint143/payload-retirement.json)
