# Stage 195 — Reuse one successful closed-record check

Prepared response reconstruction and Store commit both reproduce the same immutable decision. The candidate records successful closed-record validation on that live checked decision. A second consumer can reuse the result when its complete structured record matches. The strict input boundary, profile and module checks, exact request and parent checks, reproduction comparison and first-difference reporting still run. A different record uses the original validator. Each new checked owner starts with an empty validation bit. [Source patch](evidence/replay-validation195/candidate.patch)

The original test performed two closed checks. The candidate performs one. A changed action digest and an invalid profile reach the original error paths. A separately computed equal decision starts with an empty validation bit. The unchanged comparison suite passes 48 Core unit tests, and the candidate passes all 49 including the work regression. Five fresh Lean roots establish reuse of a pure successful check under complete value equality, false on initialization, and preservation of the continuation. Two negative cases reject unearned validation and reuse for a different record. The proof assumes immutable Rust ownership and the scoped source correspondence. [Native and kernel audit](evidence/replay-validation195/audit.json)

## Performance and exact output

On the exact `finish` and `activate` decisions from the ext4 run, the second prepared reproduction fell from **1.64–1.66 ms to 0.29–0.31 ms** at the median. Four runs switch the original and candidate order. Each uses eight warmups and 48 measured pairs per action. The first call performs closed validation and has a median of 1.66–1.69 ms in both builds. Both builds return the complete exact decision, diagnostics, reads and facts. These timings isolate prepared reproduction using archived inputs. [Native timing and frozen products](evidence/replay-validation195/archive-index.json)

The complete endpoint matched **2,768 original files**, **544 complete observation pairs** and all four fresh-process recoveries across the two orders. Each arm ran eight warmups and 128 measured operations on tmpfs with 256 objects and eight starting events.

| Order | Original p50 / p95 | Candidate p50 / p95 |
| --- | ---: | ---: |
| Original first | 45.70 / 48.79 ms | 46.92 / 50.18 ms |
| Candidate first | 45.91 / 55.88 ms | 46.59 / 51.46 ms |

The full-operation median increased by 1.22 ms and 0.68 ms. Both higher medians keep the change in the research evidence. The earlier untraced ext4 miss remains the relevant physical measure. [Full-operation audit](evidence/replay-validation195/audit.json)

The first reverse-order process hit the original scratch cap. The run receipt retains the interruption. The audit matched all 675 retained partial product files against the frozen manifest before reclaiming those reproducible copies. Completed test-build artifacts were also reclaimed after their exact digests, source and logs were retained. The successful reverse-order run used the same cap. [Resource receipt](evidence/replay-validation195/reclamation.json)

The validation bit lives on the private checked decision and records only shape validation. PR 46 is the qualification candidate. The ext4 latency miss and complete production gates remain open. [Readiness ledger](readiness.md)
