# Stage 200 — SQLite WAL through the complete Core endpoint

The native WAL prototype changed the complete ext4 median by **3.77–6.73 ms of reduction** across the two orders. The WAL medians were **54.96–56.11 ms**. Both WAL p95s meet 100 ms. The WAL medians still exceed the 50 ms target by 4.96–6.11 ms. The first and reverse local ext4 arms use 256 objects, eight starting events, eight warmups and 128 measured operations each. Both arms use jemalloc. [Exactness and timing audit](evidence/wal-endpoint200/audit.json)

| Filesystem and order | File Journal p50 / p95 | WAL p50 / p95 |
| --- | ---: | ---: |
| Tmpfs, 2 objects and 2 samples | 6.69 / 6.89 ms | 7.01 / 7.34 ms |
| Ext4, files first | 62.84 / 76.49 ms | 56.11 / 68.00 ms |
| Ext4, WAL first | 58.73 / 83.39 ms | 54.96 / 67.87 ms |

The Store calls the same Journal API and still validates the complete transition before publication. SQLite 3.54.1 retains each original canonical UTF-8 product by its original name. Support and event use separate FULL-synchronized transactions. When a reader discovers a published row, it completes a FULL checkpoint and synchronizes the directory before treating that row as established. The checkpoint uses SQLite's own VFS and lock management. The physical SQLite layout is a separate prototype. [Native transport patch](evidence/wal-endpoint200/native-wal.patch) · [Build and configuration](evidence/wal-endpoint200/archive-index.json) · [SQLite WAL durability and checkpoint semantics](https://www.sqlite.org/pragma.html#pragma_synchronous)

All **2,810 original products**, **548 complete observation pairs** and six fresh-process restarts matched. The independent audit reads the real rows from the WAL smoke database and checks their canonical bytes against the original file digests. Both timed paths still include evaluation, original support, event acceptance and durable reply delivery. The post-operation audit runs outside that interval. Its observer reads also exercise the WAL checkpoint, so the benchmark includes that checkpoint cadence between operations. [Independent outcome and timing audit](evidence/wal-endpoint200/audit.json)

Three abrupt native-process exits on ext4 exercised the boundary before support, after durable support, and after the event. The fresh process rejected the missing original, retried once from support, and recovered the accepted original without appending, respectively. A clean run established the exact original for comparison. [Native fault receipts and endpoint sources](evidence/wal-endpoint200/archive-index.json)

The first WAL layout kept large payloads in the name-keyed B-tree. It exited before completing the resource-bounded trial. All 578 available products matched the original manifest. A probe on its 237 exact persisted rows measured 826 µs CPU per missing-name lookup with that layout and 15 µs with a separate compact unique index. The final prototype uses that separate index. The archive retains all 237 exact payloads from the interrupted run. [Layout probe and retained rows](evidence/wal-endpoint200/archive-index.json) · [SQLite guidance on large rows](https://www.sqlite.org/withoutrowid.html#when_to_use_without_rowid)

The study covers one large resident workload and the tested process-exit boundaries. Qualification still requires device-level power-loss tests, cross-writer recovery and checkpoint pressure tests, dependent policy and migration coverage, format compatibility or migration, longer-history lifecycle measurements, and complete source correspondence. The file Journal remains the release candidate. [Readiness ledger](readiness.md)
