# Stage 610 — Linted wire decoder quality and resident latency

All 13 canonical gates passed on Rust tree `545ef354b28814a26f523f8528481150fa7046f4`. The workspace test gate recorded 1,797 passes and 29 ignored cases. The external consumer recorded 143 passes.

The exact linted decoder candidate met **p95 ≤ 65 ms in 5 of 5 resident cohorts** on the ext4 guest. Each cohort kept all 128 measurements after eight warmups. The interval ends after durable commit and performed response delivery. All six runs, including the smoke run, match the frozen products and restore the original response in a fresh process without appending.

| Resident cohort | p50 (ms) | p95 (ms) | Samples above 65 ms | 65 ms p95 target |
|---|---:|---:|---:|---|
| 02-n2-h8-candidate | 20.83 | 23.00 | 0 | Met |
| 03-n256-h8-candidate | 55.78 | 61.79 | 3 | Met |
| 04-n2-h128-candidate | 22.32 | 23.58 | 0 | Met |
| 05-n256-h128-candidate | 55.54 | 57.86 | 0 | Met |
| 06-n256-h8-candidate | 56.74 | 60.08 | 4 | Met |

In the slowest cohort, the commit-with-recovery median was **47.01 ms** among the seven slowest total operations and **38.52 ms** among the rest. The corresponding preparation medians were **13.68 ms** and **12.92 ms**. These phase medians use the same operations in each group.

The initial launcher stopped at the quality process exit. The successful quality receipt was retained. Endpoint linking then resumed from the completed release libraries after replacing the cross-mount hard links with copies checked against the pinned model inputs. Measurement ran from the original guest mount under the same frozen workload and timing contract.

The intended durable deployment still requires qualification. Complete release correspondence and production acceptance remain open. [Evidence verifier](evidence/linted-decoder-qualification610/verify_packet.py)
