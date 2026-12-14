# Resident latency and Journal recovery on the formatted Core candidate

The exact Rust tree `f991097c41674442399c5141b2b660d536ddb47b` met the 65 ms p95 target in all five timed LegacySync runs. Each run used eight warmups and 128 measured transitions on the frozen ext4 guest configuration.

| Population | Starting history | p50 (ms) | p95 (ms) |
|---:|---:|---:|---:|
| 2 | 8 | 20.86 | 22.08 |
| 256 | 8 | 57.60 | 62.35 |
| 2 | 128 | 21.55 | 24.32 |
| 256 | 128 | 56.80 | 59.97 |
| 256 | 8, repeated | 57.36 | 64.91 |

The slowest timed run passed by 0.089 ms. All six runs, including smoke, preserved 3,721 original products byte for byte and returned the exact response after a fresh restart with no added event. Establishment and cold recovery are separate operations. In the 256-object, 128-step case they took 8.50 and 17.07 seconds, respectively.

The same tree passed all 13 canonical gates. A separate locked release build passed nine Journal process tests and 28 Journal integration tests. An independent process trace observed 72 forced exits and four returned injected errors. This verifies recovery under those process interruption schedules on the guest. Power-loss validation on the intended storage device and the remaining production requirements are open.

The endpoint was linked after restoring the exact pinned jemalloc artifact from the signed Nix cache. The verified allocator hash and four symbol bindings match the existing profile. The result auditor was rebound to the actual candidate commit and tree before the run closed. The original measurements, workload and threshold were retained.

[Evidence index](evidence/formatted-resident-journal667/archive-index.json) · [Receipt verifier](evidence/formatted-resident-journal667/verify_packet.py)
