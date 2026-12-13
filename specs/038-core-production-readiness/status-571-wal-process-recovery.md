# Stage 571 — Process interruption and recovery with the current WAL candidate

The current SQLite WAL candidate recovered the exact original Core response after three interruption schedules and a clean control. The instrumented Session driver links the same Stage 568 release libraries. It opens the experimental WAL path explicitly and induces the process exits at the public Backend calls. The candidate tree is `e124b466f566dfc8a4b02da95aaf6184c504e0a4`. All runs used the local ext4 guest with 256 objects and an eight-step starting history.

| Point of interruption | Durable logical state on reopen | Result |
| --- | --- | --- |
| Clean control | Support and event | Recovered the exact original without appending |
| Before saving operation support | Neither support nor event | Core refused recovery and kept the original head |
| After saving operation support | Support only | Fresh recovery retried once and returned the exact original |
| After the event commit, before delivery | Support and event | Fresh recovery returned the exact original without appending |

A separate in-memory execution established the expected transition and response before each fault. Fresh processes checked the exact head, transition and response. The SQLite reader recorded the persisted canonical rows before and after recovery. The support-only case added the original event, the existing rows remained byte-identical, and every recovered row matched the clean control.

The scheduled exits exercise logical publication boundaries on the guest. The deployment device power-loss, concurrent-writer and WAL checkpoint pressure tests, storage compatibility and migration remain open.

The [evidence packet](evidence/wal-process-recovery571/archive-index.json) includes the scoped driver, release-library bindings, interruption logs, logical manifests and the independently expected response and transition. Run `python3 -B verify_packet.py` from that directory to recheck the archived results.
