# Assembly candidate quality and resident latency

All 13 canonical gates passed on Rust tree `4d83d67745aee32bc76a52f053634beb4f5ae5f1`. The workspace test gate recorded 1,797 passes and 29 ignored cases. The external consumer recorded 143 passes.

The exact assembly candidate met **p95 ≤ 65 ms in 2 of 5 resident cohorts** on the ext4 guest. Each cohort kept all 128 measurements after eight warmups. The interval ends after durable commit and performed response delivery. All six runs, including the smoke run, match the frozen products and restore the original response in a fresh process without appending.

| Resident cohort | p50 (ms) | p95 (ms) | Samples above 65 ms |
|---|---:|---:|---:|
| 02-n2-h8-candidate | 21.64 | 29.40 | 3 |
| 03-n256-h8-candidate | 61.02 | 93.81 | 51 |
| 04-n2-h128-candidate | 22.60 | 33.54 | 2 |
| 05-n256-h128-candidate | 58.33 | 84.41 | 22 |
| 06-n256-h8-candidate | 60.57 | 66.61 | 12 |

In the slowest cohort, the commit-with-recovery median was **71.70 ms** among the seven slowest total operations and **41.85 ms** among the rest. The corresponding preparation medians were **13.50 ms** and **13.74 ms**. These phase medians use the same operations in each group.

The first smoke check stopped because its archived restart reference had not been staged. The frozen reference was restored before retrying. The five timed cohorts belong to the successful campaign.

The intended durable deployment still requires qualification. Complete release correspondence and production acceptance remain open. [Evidence verifier](evidence/assembly-qualification553/verify_packet.py)
