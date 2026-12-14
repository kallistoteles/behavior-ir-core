# Resident latency on the combined read and action release candidate

The exact `6913f619654afcaf8783ce6852f19f547fb37020` candidate met p95 ≤ 65 ms in **5 of 5** frozen resident LegacySync cells. The highest p95 was **59.014 ms**. All 3,721 original products and 6 fresh no-append restarts matched exactly, including the smoke run.

| Population | Starting history | Repeat | p50 (ms) | p95 (ms) | Prior p95 (ms) | ≤65 ms |
| ---: | ---: | --- | ---: | ---: | ---: | :---: |
| 2 | 8 | first | 21.465 | 23.161 | 22.077 | pass |
| 256 | 8 | first | 57.332 | 59.014 | 62.347 | pass |
| 2 | 128 | first | 21.707 | 23.256 | 24.324 | pass |
| 256 | 128 | first | 55.742 | 57.378 | 59.969 | pass |
| 256 | 8 | second | 56.698 | 58.642 | 64.911 | pass |

Each measured cell used eight warmup operations and 128 samples. The endpoint linked the pinned jemalloc allocator and ran on guest ext4. The reported interval covers request decoding, prepare, durable commit and delivery of the original response. The timings use nearest-rank percentiles. The comparison column comes from the earlier exact campaign on the same recorded guest profile.

The candidate passed all 13 repository quality gates before the resident build. The current Journal process-interruption run, static package verification, intended-device power-loss qualification and full production proof obligations have separate evidence.

[Same-source quality results](status-699-combined-candidate-quality.md) · [Evidence manifest](evidence/combined-resident700/archive-index.json) · [Packet verifier](evidence/combined-resident700/verify_packet.py) · [Production readiness assessment](readiness.md)
