# Stage 215 — Paired diagnosis of the 128-event latency miss

Two builds of the original file-Journal architecture ran the 256-object, 128-event case in opposite pair orders on the same local ext4 guest. The versions are the earlier combined Journal tree and the corrected tree with exact initialization references. Both use the same allocator, frozen request inputs and response checks. Each of the four cohorts began with eight warmups and measured 128 complete resident operations. [Raw timing and exactness receipts](evidence/paired-latency215/archive-index.json) · [Audit](evidence/paired-latency215/audit.json)

| Order | Tree | p50 (ms) | p95 (ms) | 65 ms result |
| --- | --- | ---: | ---: | --- |
| 1 | Previous | 54.99 | 69.10 | Miss |
| 2 | Corrected | 56.48 | 67.38 | Miss |
| 3 | Corrected | 56.72 | 68.33 | Miss |
| 4 | Previous | 57.65 | 67.64 | Miss |

The earlier tree meets 65 ms in 0 of two paired runs. The corrected tree meets it in 0 of two paired runs. Every run reproduces the exact original product manifest and a fresh process recovers the delivered response without append.

Across the four cohorts, the median preparation time among each cohort’s seven slowest operations ranges from 12.47–13.35 ms. The corresponding commit medians range from 50.19–58.88 ms and delivery from 4.73–5.42 ms. Commit accounts for the largest share of the sampled slow operations. The origin reference check runs before the timed resident loop. Attribution within the commit phase requires separate evidence about its computation and I/O.

The original corrected-tree campaign remains three passing cohorts of five. The paired diagnostic isolates the comparison to its 128-event case. Resident latency acceptance remains open. [Frozen campaign](status-214-corrected-candidate-latency.md)
