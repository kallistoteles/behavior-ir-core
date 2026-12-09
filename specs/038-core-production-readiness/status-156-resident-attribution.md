# Resident latency is concentrated in exact evidence work

The current 256-object release trace measured **64.67/68.86 ms** p50/p95 at eight starting steps and **61.29/64.81 ms** at 128 starting steps. Response reconstruction and governance candidate work each account for about 11 ms at the median. The timed diagnostic matched all eight original observations and all 1,526 retained files across the two workloads and smoke case. Each fresh process recovered its original response and exact history without an append. [Raw trace receipts](evidence/resident156/) · [Paired reference](status-154-paired-journal.md)

## Where one resident action spends its time

The trace uses the Stage 155 source with temporary native probes and the same public endpoint and archived inputs as Stage 154. The trial ran on isolated tmpfs. The large cells have 128 measured operations apiece after eight warmups. The table shows medians of inclusive intervals.

| Interval | 256 objects, 8 steps | 256 objects, 128 steps |
| --- | ---: | ---: |
| Complete transition | 64.67 ms | 61.29 ms |
| Preparation | 25.43 ms | 23.87 ms |
| Invoke resolved capability within preparation | 10.43 ms | 9.58 ms |
| Governance candidate work across preparation and commit | 10.72 ms | 10.40 ms |
| Commit with recovery | 37.08 ms | 35.65 ms |
| Exact response reconstruction check within commit | 11.05 ms | 10.50 ms |
| Store commit within commit with recovery | 18.90 ms | 18.15 ms |
| Journal support publication | 3.74 ms | 3.72 ms |
| Journal event publication | 0.17 ms | 0.19 ms |

There are four candidate lookups per measured operation and one fresh normalization. The candidate total includes the normalization, memo budget check and lookups. Store commit, hashing, candidate checks and storage spans can overlap. The physical barriers are cheap on tmpfs, and the prescribed ext4 qualification remains open. [Bound source and compiler](evidence/resident156/build.json.gz) · [Diagnostic profile](inputs/resident156/profile.json)

Recomputing the percentiles after subtracting the recorded response reconstruction time alone leaves p50 at **53.34/50.75 ms** across the two large cases. Subtracting candidate time alone leaves **53.85/50.67 ms**. An equal proportional reduction in both spans would require approximately **67% and 53%**, respectively, to reach 50 ms with all other measured time held fixed. This is arithmetic on individual samples. It quantifies why the resident target needs savings across more than one phase while preserving exact evidence. [Budget recheck](evidence/resident156/budget.json)

## Isolated decoder result

The 0.8 record decoder currently clones a complete materialized value before decoding its closed typed product. A separately built variant passes the same immutable value by reference to serde's typed deserializer. It matched the two exact retained decisions and every result or error in 180 additional input cases. Per-decoder medians fell from **1.92 to 1.39 ms** on both decisions. This is about **0.53 ms per call** on these inputs. The measured resident transition remains on the original decoder. [Decoder comparison](evidence/resident156/decoder-result.json)

## Native gate and fixture repair

The earlier repository gate failed when a freshly written mock solver returned Linux error 26 at startup. The existing version fixture already used a bounded retry for that busy-file condition. The draft candidate now shares that retry between the two fixtures. A deterministic local control holds the write descriptor open, reproduces error 26, releases the descriptor and verifies that the launched mock's extra protocol response remains rejected. An unrelated missing-executable error still propagates. The new hosted consumer passed 143 test occurrences on the exact candidate tree. The full repository gate was running at publication. [Failed gate](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48424372916) · [Local red and green](evidence/resident156/solver-fixture-control.json) · [Fixture commit](https://github.com/kallistoteles/behavior-ir-core/commit/f33237e534d4aabe1be0b1545be166e0d4b15e46) · [New native gate](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48428025935)

The performance, ext4 qualification and full source-level proof criteria remain open. The production-readiness ledger is **15 of 52 tasks complete**. [Readiness ledger](readiness.md)
