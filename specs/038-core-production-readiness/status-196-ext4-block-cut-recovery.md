# Stage 196 — Recovery at ext4 block-write cuts

The exact PR 46 Core and Store libraries passed recovery checks on 34 ext4 images reconstructed from recorded block writes during one `finish` operation. The workload used 256 objects and an eight-event parent. An in-memory execution established the expected origin, parent, accepted history, transition record and response before the write began. A separate process opened each reconstructed filesystem and used the public Session API to check the recovered outcome. [Exact inputs, kernel trace and test results](evidence/blockcut196/archive-index.json)

| Recovered state | Block-entry prefixes | Native outcome |
| --- | ---: | --- |
| Neither support nor event present | 16 | Recovery refused the absent operation ID and preserved the exact parent. |
| Original support present, event absent | 16 | Recovery established the exact parent, retried once and delivered the original response. |
| Original support and event present | 2 | Recovery established the exact accepted history and delivered the original response without appending. |

All 34 images kept the original nine-file prefix byte for byte. Every visible original support or event file matched the completed run. The accepted event was never visible without its support. Removing support from a separately reconstructed accepted image caused `SESSION_OPERATION_MISSING`. Replacing the recorded response caused `SESSION_OPERATION_OBSERVATION_INVALID`. Both negative controls preserved the published history. [Independent outcome and image audit](evidence/blockcut196/audit.json)

The experiment used Linux 6.18.55, ext4 `data=ordered`, two disposable loop devices and the kernel's `dm-log-writes` target. It tested each recorded block-entry prefix between the start of recoverable commit and its successful return, including ten marker or completed flush/FUA boundaries. A separate run replayed the same records with the kernel documentation's linked userspace replayer and matched all 34 full-image SHA-256 digests. Normal ext4 journal recovery ran on mount before each Core check. [Kernel logging and ordering model](https://docs.kernel.org/admin-guide/device-mapper/log-writes.html) · [Pinned independent replayer](https://github.com/josefbacik/log-writes/tree/7b70d8a6863c5de30933d42a7672d35d01d2dc6c)

The compiler's first harness build lacked two bindings used by the unchanged model fixture. The first log parser expected mark text to include a NUL in its counted length. Both failures are archived. The corrected parser reused the original kernel capture. [Reproduction archive](evidence/blockcut196/archive-index.json)

This is evidence for one workload under the recorded write ordering. Final device qualification still needs the intended deployment hardware, coverage of migration and other publication paths, and stated assumptions for torn, reordered or lost writes outside the captured prefixes. Full P5 source correspondence, the ext4 latency gate and release acceptance remain open. [Readiness ledger](readiness.md)
