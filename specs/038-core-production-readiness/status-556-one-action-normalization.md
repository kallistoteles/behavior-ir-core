# Stage 556 — One action accumulator normalization

The trial removes one of the two modular inversions performed for a normal action that changes an entity. Across both orders, the candidate saves 2.13–3.03 ms at the complete median. The p95 result moves in opposite directions and both candidate runs exceed 65 ms. The candidate remains a scoped trial.

## Exact transformation

The original action commit takes a single immutable accumulator with numerator `n` and denominator `d`. The state identity derives its 384-byte input from `n · d⁻¹ mod p`. Later, the head independently computes the same normalized value and places its hexadecimal representation in `acc_num` with `acc_den` equal to `1`.

The candidate calls the existing normalization once at the original state identity step. It derives the same 384-byte hash input and the same two head fields from that result. A denominator that fails normalization still fails at that step with the existing error. No state/history encoding, hash domain, authorization check, or I/O barrier changes. The two-file candidate is `307a640cf02fc4e602cca590767e23d086cd6058` (`e243df32177066585a9ec9e0e5d15edd9b4f2db5`), built from the Stage 553 assembly source.

## Paired resident run

The baseline and candidate used the same original harness, environment and frozen one-entity action. Each run starts with 256 objects and an eight-step history, then records 128 transitions after eight warmups. The four trials ran sequentially in the following order on one guest boot. Times are milliseconds.

| Order | Source | Complete p50 | Complete p95 | Commit p50 | Commit p95 |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | Baseline | 57.61 | 73.22 | 39.88 | 53.84 |
| 2 | Candidate | 54.58 | 68.20 | 37.30 | 49.71 |
| 3 | Candidate | 54.30 | 88.39 | 37.00 | 65.84 |
| 4 | Baseline | 56.43 | 79.07 | 38.87 | 50.66 |

All four runs matched their 692 frozen retained products and their exact original observations. Each run recovered its last committed response without appending in a fresh process. The candidate passed the scoped action commit, resulting-state/history, strict-profile replay, lifecycle creator and accumulator suites.

The data support a small improvement in the typical commit time. The p95 differences are −5.01 ms in the first ordering and +9.31 ms in the second. The second candidate run also has a higher p95 for response delivery than its paired baseline. These observations lack per-call filesystem attribution, so the complete latency difference cannot be assigned to one operation. This trial neither closes the five-cell release gate nor qualifies the intended deployment device.

The [evidence packet](evidence/normalize-and-fields556/archive-index.json) contains the source diff and binding, both endpoint identities, every timed measurement, exact products, and the scoped test receipt. Run `python3 -B verify_packet.py` from that directory to recompute the comparison and check its receipts.
