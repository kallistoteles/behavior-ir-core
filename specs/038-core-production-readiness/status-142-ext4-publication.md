# The composed endpoint on ext4

The same compiled endpoint from the tmpfs comparison ran on local ext4, with 256 objects, eight initial steps and two actions per path. Each run reproduced all eight observations and all 22 non-timing reference files. Fresh processes recovered the original response and exact history at position 10 without an append. The capture wrapper observed zero forwarded transitions on the ordinary path and ten on the handoff path. [Untraced ext4 run](evidence/endpoint142/ext4.json.gz) · [Endpoint replay controller](inputs/endpoint142/run_ext4.py)

| Action | Ordinary path complete | Handoff complete |
| --- | ---: | ---: |
| Finish | 114.16 ms | 97.94 ms |
| Activate | 98.22 ms | 132.05 ms |

The two observations per path differ in both directions. They establish exact behavior on this ext4 scope and leave the latency targets unverified. The diagnostic isolated the writable directory and reserved 9 MiB of temporary growth. The existing 6 GiB reserve continues to govern the canonical matrix.

## Publication barriers and a delivery error

A separate traced run produced the same 22 files and recovered the same head. Both actions issued a file sync before each support and event rename, followed by a journal directory sync. The reply file and its directory synced after both publications. Across these two traced actions the support syncs accounted for 13.60 ms, event syncs for 13.56 ms, and reply syncs for 27.71 ms of reported syscall time. These intervals include tracing and are separate from the untraced endpoint timings. [Syscall trace](evidence/endpoint142/barriers.strace.gz) · [Parsed order](evidence/endpoint142/barriers.json.gz)

The error control injected `EIO` at the second reply's file sync after the event's directory sync. The endpoint returned an error. All 13 persisted journal JSON files matched the successful run byte-for-byte. A fresh process supplied with the independently retained origin and head recovered the exact original reply at position 10 without appending an event. [Injected syscall](evidence/endpoint142/delivery-eio.strace.gz) · [Fault and recovery receipt](evidence/endpoint142/delivery-eio.json.gz)

This covers successful ext4 publication and one reply-sync failure at the endpoint. The full disk-backed lifecycle, power-loss qualification and frozen 50/100 ms latency measurement remain open.
