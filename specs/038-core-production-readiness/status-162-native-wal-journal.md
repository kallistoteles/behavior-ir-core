# Stage 162 · Native WAL Journal

The Linux Journal can use SQLite WAL for its canonical publication documents. The default opens the existing file format. An explicitly provisioned empty root can use the new format by enabling `journal-sqlite` in the Store or Engine and opening it with `JournalBackend::open_wal`.

The candidate uses bundled SQLite 3.54.1. The workspace lock preserves all 123 prior packages and adds 12 for the optional transport and its build. Native source and tree are `b2af109a19c10af4318663721822183882eabccd` and `7f169b9de76b9d879df709bf1f1a4f894c337ee0`. The parent is the Stage 160 native draft `29bc261f80842fdfe0000680573b19db0a382d52`.

## What the backend preserves

The stable Journal writer lock still serializes refresh, compare-and-set, publication and load operations across handles. The database table stores the existing filename and exact canonical document bytes. Both transports use the existing inventory checks, name validation, typed decoding, publication bounds, cache update and Session recovery. Existing file roots and WAL roots are distinct on disk. A retained current file handle checks the WAL marker under the writer lock even if compiled without SQLite. Configure a fresh private root before handing it to applications. Mixing old binaries against an uninitialized root is outside the format contract.

The support document and the transition remain two ordered durable transactions. The successful support write precedes attempted event publication. An uncommitted transaction has no acknowledged document. A newly discovered committed row goes through typed decoding and a persistence barrier on the database, WAL and directory under the same lock before Journal exposes it. SQLite uses `synchronous=FULL` for every writer connection. The root must already be durable and privately owned by the deployment host. Backup and restore must retain a consistent SQLite database and WAL.

For a prefix in the tested format, project each committed SQLite row to the file document with the same name and byte payload. Initial creation adds the genesis document. Physical publication inserts exactly one document and rejects an existing key. Session recovery can reuse retained support for the same original operation. Process exits can leave the prior set or the set containing the single committed document. The common Journal replay and Session validation then use the same inputs on either transport. This source review argument covers the locked persistence seam under the SQLite and filesystem durability premises. The general Rust-to-mathematics proof and host power-loss qualification remain open.

## Actual native evidence

| Case | Transport | Samples | p50 ms | p95 ms | Commit and recovery p50 ms | Cold restart ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| smoke | files | 2 | 100.62 | 141.87 | 73.40 | 1511.61 |
| smoke | wal | 2 | 74.11 | 89.74 | 40.37 | 2470.68 |
| n256-h8-native32 | files | 32 | 69.04 | 93.13 | 46.10 | 5063.58 |
| n256-h8-native32 | wal | 32 | 89.10 | 121.21 | 55.49 | 18690.72 |
| n256-h8-native32 | WAL, workspace lock | 32 | 89.87 | 131.30 | 56.32 | 18009.88 |

The selected ext4 run compared 210 archive files in the long cohort. Across its 32 measured operations, the two ordered WAL commits took a median 9.94 ms combined. Prepare took 25.23 ms at its median. There were a median 42 SQLite reads per operation, with 21.70 ms combined. The measured intervals recorded 0 visible-publication recovery barriers. Phase timings overlap where traces are nested. The paired comparison uses the same profile and one sequential diagnostic pass per transport.

The endpoint measures the existing Session prepare, original-response retention, transition publication, confirmation and durable response delivery. Separate ordinary InMemory execution yields the expected values. The audit compares all eight original products, snapshots, exact history identities, response bytes, retained recovery support and event bytes. The separately launched consumer recovers the exact retained response and verifies the unchanged history tip. SQLite runs also verify the durable transaction trace, execute SQLite's quick check, and export every canonical row to compare its checksum with the archived file-format products. The long cell compares the archive through operation 40, including its exact response on restart. The two measured smoke rows per transport are diagnostic.

Native Journal tests passed with the exact locked SQLite build (12) and with the default configuration (9). The WAL matrix uses four real child-process exits on ext4. Before and after each of the two commits, the test checks support visibility, the exact history from an independent file-backed run, exact redelivery after retry or recovery, and absence of an additional event. The suite also covers crossing formats and an existing file handle that encounters a WAL marker.

The Stage 160 control originally only accepted two or 128 measured operations. The 32-operation control build adds that sample count to the benchmark harness and links the hash-verified Stage 160 libraries. The unsuccessful invocation with the old harness is retained with the source-bound replacement receipt.

The first SQLite probe resolved `hashbrown` 0.17.2 for the statement cache. The repository locks 0.17.1. The exact-lock WAL repeat uses the repository versions and checksums for every registered dependency in that probe. Its timing was collected in a later pass on the same filesystem and profile dimensions, with two extra trace points. The report retains the original paired comparison and identifies the locked repeat separately.

## Decision

The longer native diagnostic reached 89.87 ms p50 and 131.30 ms p95 against the 50 and 100 ms targets. Keep the file-backed Journal for release evaluation and retain WAL as an opt-in research candidate. The two WAL transactions took less time than the file publication barriers in the paired run. Repeated SQLite reads added substantial time to the Session path. Cold restart also took longer in the WAL arms.

On the 32 file-backed operations, subtracting both support and event sync intervals from each original sample leaves 54.89 ms p50 and 60.89 ms p95. This diagnostic treats those four barriers as free and still exceeds the median target. The remaining work includes Session preparation, recovery support, commit validation and response delivery. [Per-sample accounting](evidence/resident162/file-barrier-residual.json)

WAL genesis and migration process-exit coverage, production storage rollout, power-loss durability, full action coverage on WAL, canonical cross-scale latency, and independent production acceptance remain open. The canonical production gate and 52-item readiness ledger retain their existing criteria.

The Stage 162 hosted jobs completed on the verified draft merge tree. All 13 repository gates passed with 2,002 successful Rust test occurrences and 34 pre-existing ignores. The independent consumer passed 143 tests. These jobs exercised the default configuration. The optional WAL path has its separate native tests with the feature enabled. [Hosted results bound to the exact tree](evidence/resident162/hosted-default-completed.json)

[Native source](https://github.com/kallistoteles/behavior-ir-core/commit/b2af109a19c10af4318663721822183882eabccd) · [Draft PR 41](https://github.com/kallistoteles/behavior-ir-core/pull/41) · [Hosted default gate](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48451101405) · [Reproduction archive](evidence/resident162/exact-evidence.tar.gz)
