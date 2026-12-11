# Stage 201 — Reuse one successful facts decode

Complete ext4 medians fell in both orders, with changes of -12.61 and -1.62 ms. The experimental stack still misses the complete resident target. Keep the candidate patch in research and retain the file Journal on PR 46. [Exactness and latency audit](evidence/replay-facts201/audit.json)

Both arms use the same Stage 200 SQLite WAL transport, jemalloc, endpoint workload and original product interval. Each ext4 arm starts with 256 objects and eight historical transitions, then runs eight warmups and 128 samples. The smoke case uses two objects and two samples.

| Filesystem and order | Reference complete p50 / p95 | Candidate complete p50 / p95 | Reference commit p50 / p95 | Candidate commit p50 / p95 |
| --- | ---: | ---: | ---: | ---: |
| Tmpfs smoke | 7.11 / 7.59 ms | 7.27 / 7.27 ms | 5.52 / 5.92 ms | 5.53 / 5.58 ms |
| Ext4, reference first | 64.89 / 80.49 ms | 52.28 / 56.94 ms | 36.49 / 46.88 ms | 34.90 / 36.93 ms |
| Ext4, candidate first | 53.61 / 76.12 ms | 51.99 / 57.04 ms | 35.90 / 49.40 ms | 34.77 / 36.44 ms |

The commit-with-recovery medians changed by -1.59 and -1.13 ms. The timer for the complete operation also includes preparation, response writing and both file and directory synchronization. Median delivery was 13.96 versus 4.53 ms in the first pair and 4.56 versus 4.45 ms in the reverse pair. The individual phase medians describe separate distributions, and the complete differences include I/O variation. [Raw timing and build receipts](evidence/replay-facts201/archive-index.json)

The original retained replay parsed the same facts object twice. The candidate binds one successful decode to the exact immutable JSON node and borrows that node during current-record validation. An equal copy still needs validation. The tests exercise malformed facts, preserved errors, historical and current formats and the exact request, parent and module bindings. The original implementation fails the decode-count regression with two calls. The candidate passes all 53 scoped Core tests. [Rust patch](evidence/replay-facts201/replay-facts.patch)

All 2,810 original products and 548 full observation pairs matched the frozen manifests. All six fresh restarts delivered the exact accepted response and preserved the head. An independent audit rechecked the smoke database rows against the original product manifest and recomputed p50 and p95 from the raw samples. [Exactness and latency audit](evidence/replay-facts201/audit.json)

Build setup required the matching behavior-verify binary and a fresh executable digest after closure rewriting. The first suite run also needed archived read and invocation fixtures. The archive retains the available failed receipts. The isolated run reclaimed 328.56 MiB of closed duplicate Stage 195 products after byte comparison against the archived manifest and retained originals. [Archive index](evidence/replay-facts201/archive-index.json)

A fresh scan of exact PR 46 source reproduced the candidate inventory for 71 Rust files, 19 schemas and 15 families, including both invocation replay identities. Per-construct outcome and Safety coverage, actual-source P1–P8, full lifecycle measurements and deployment qualification remain open. [Candidate inventory](coverage-release-candidate.json.gz) · [Verification receipt](evidence/replay-facts201/coverage-release-candidate.json)
