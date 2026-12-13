# Stage 573 — Competing writers on the current WAL candidate

Two independent Core Session processes prepared different single-object transitions from the same verified head. The driver stopped each process immediately before it entered the actual WAL Journal compare-and-swap. Both recovery-support records were already durable. The two processes used the exact release libraries from the [WAL resident matrix](status-572-wal-resident-matrix.md).

| Schedule | Accepted transition | Other transition | Fresh recovery |
| --- | --- | --- | --- |
| Writer A entered compare-and-swap first | A | `STATE_CONFLICT` | Exact A, B rejected |
| Writer B entered compare-and-swap first | B | `STATE_CONFLICT` | Exact B, A rejected |
| Both gates released together | B | `STATE_CONFLICT` | Exact B, A rejected |

Every schedule produced one new event. The independent in-memory reference computed a different exact response, transition and head for each writer before either ran on WAL. A fresh process recovered the winner's original response, refused the other operation with `SESSION_OPERATION_CONFLICT`, and left the head and all canonical publication rows unchanged. The retained operation support was identical before and after the compare-and-swap.

The fixture uses 256 objects and an eight-step starting history on the ext4 guest. One transition finishes child `c0000` and the other finishes `c0001`. The host process barrier records the point at which both calls are prepared to enter compare-and-swap. These schedules cover competing action writers at this boundary. Other action profiles, checkpoint pressure, format migration and power-loss tests on the intended device remain open.

The [evidence packet](evidence/wal-competing-writers573/archive-index.json) includes the scoped driver, release-library bindings, original transition references, ordered receipts and the exact durable bytes for both support records and each accepted event. Run `python3 -B verify_packet.py` from that directory to recheck the archived results.
