# Stage 199 — Allocator cost in the complete Core endpoint

Relinking the exact PR 46 endpoint with jemalloc reduced the complete 256-object tmpfs median by **12.73–15.46 ms** across two run orders. On local ext4, the change reduced the median by **16.34–19.22 ms**. Both ext4 medians exceed the 50 ms target by 6.82–8.09 ms. Both p95s meet the 100 ms target. Every run used the same product and recovery contract, the same compiled Core libraries, 256 objects, an eight-event parent, eight warmups and 128 measured operations. [Independent outcome and timing audit](evidence/allocator199/audit.json)

| Filesystem and order | glibc p50 / p95 | jemalloc p50 / p95 | mimalloc p50 / p95 |
| --- | ---: | ---: | ---: |
| tmpfs, glibc first | 47.83 / 55.73 ms | 35.11 / 38.42 ms | 36.06 / 38.84 ms |
| tmpfs, glibc last | 51.10 / 56.14 ms | 35.65 / 40.13 ms | 35.13 / 38.09 ms |
| ext4, glibc first | 76.04 / 105.25 ms | 56.82 / 71.10 ms | — |
| ext4, glibc last | 74.43 / 79.61 ms | 58.09 / 74.32 ms | — |

The two replacements were separately linked and checked for actual `malloc`, `calloc`, `realloc` and `free` bindings. All arms resolved the same glibc runtime. The first jemalloc package exported prefixed symbols and was refused by the binding check. The initial mimalloc executable selected an incompatible transitive glibc component. The tested variants bind the original runtime closure directly and retain the other library inputs. A Python module-name collision stopped the first ext4 launcher before it measured any operations. The archive retains that launch failure. The ext4 comparison used the replacement with the lower worst tmpfs median across both orders. [Link receipts, selection rule and raw measurements](evidence/allocator199/archive-index.json)

On the first tmpfs order, the selected allocator reduced preparation from 16.95 to 12.86 ms and commit with recovery from 29.47 to 21.57 ms at the median. These are separately measured phases. The endpoint still performs its full publication and delivery work. Across the 10 runs, the independent audit matched **6,920 original files**, **1,360 complete observation pairs** and all 10 fresh-process responses without appending. The controller retained the raw measurements and exact manifests before reclaiming 823.9 MiB across the closed, reproducible scratch scopes. [Audited outputs](evidence/allocator199/audit.json)

The study tests one hardware and operating-system configuration at an eight-event parent. It uses a separate bounded execution profile and retains the original qualification admission requirements. The full lifecycle matrix, the longer-history physical cell, production dependency and recovery qualification, and the complete formal gates remain open. PR 46 remains the existing qualification candidate. [Readiness ledger](readiness.md)
