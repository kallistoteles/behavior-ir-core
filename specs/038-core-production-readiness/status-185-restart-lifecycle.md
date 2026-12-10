# Stage 185 — Recovery across the operation lifecycle

The exact PR 44 build recovered the original response in all 16 fresh-process cases. Each run opened a new Store over independently checked prefix files, recovered the existing operation and wrote its original bytes. The entire journal directory still matched the expected file names and bytes after every run. No case appended a transition or support record. [Results and independent audit](evidence/lifecycle185/audit.json)

## Fresh-process recovery

| Objects | Initial history | After 1 operation | After 8 | After 32 | After 128 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 0.054 s | 0.087 s | 0.204 s | 0.623 s |
| 2 | 128 | 0.616 s | 0.641 s | 0.742 s | 1.185 s |
| 256 | 8 | 1.218 s | 1.852 s | 3.742 s | 11.246 s |
| 256 | 128 | 10.840 s | 11.857 s | 13.596 s | 21.537 s |

Each cell is one observation on diagnostic tmpfs. The interval includes program and Store opening, Session recovery, the original delivery and post-delivery history and byte checks. The filesystem page cache was not evicted. The measurements do not supply a latency distribution or qualify the release on ext4. [Frozen workload and exact recovery evidence](evidence/lifecycle185/archive-index.json)

With 256 objects and 128 initial steps, logical journal bytes increase from 15.28 to 70.10 MiB over the four prefixes. The sampled process RSS high-water mark increases from 180.7 to 334.7 MiB. The two shortest 2-object runs ended between memory samples, so their memory results are absent. [Machine-readable lifecycle results](evidence/lifecycle185/audit.json)

## Establishment and retained operations

These sums come from contiguous spans of the Stage 178 native timings. Establishment is reported separately from the actual retained operations and from fresh-process recovery. The archive retains all per-operation spans, warmed-prefix sums, and totals including the full original observations and independent comparison work.

| Objects | Initial history | Establishment | First operation | First 8 | First 32 | First 128 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 0.035 s | 0.007 s | 0.056 s | 0.212 s | 0.848 s |
| 2 | 128 | 0.526 s | 0.006 s | 0.051 s | 0.201 s | 0.833 s |
| 256 | 8 | 0.745 s | 0.045 s | 0.316 s | 1.300 s | 5.846 s |
| 256 | 128 | 8.987 s | 0.042 s | 0.318 s | 1.333 s | 5.906 s |

For the long 256-object case, one establishment took longer than the first 128 retained product operations combined. Including establishment, full observations and independent reference work, those 128 operations took 53.875 s in the retained run. Re-establishment is still a separate performance constraint for consumers that reopen frequently. [Timing spans and comparison inputs](evidence/lifecycle185/archive-index.json)

## Physical qualification

The fresh preflight measured 990,670,848 bytes free on root against a floor of 8,589,934,592 bytes, and 3,826,556,928 bytes free on data against a floor of 4,009,754,624 bytes. Both recorded allocations have expired. The physical run was not admitted. No historical storage was reclaimed to conduct the tmpfs experiment. [Physical preflight](evidence/lifecycle185/physical-admission.json)

The frozen recovery workload uses the exact candidate binary and the independently archived reference observations and product manifests. Four evidence controls reject an altered reply, wrong event identity, a receipt reporting an append, and a stopped child. Runtime invalidation, competing-writer, reconciliation and delivery failures have separate scoped results. Their integration into the complete lifecycle release run, the physical profile and whole-source correspondence remain open. [Readiness ledger](readiness.md)
