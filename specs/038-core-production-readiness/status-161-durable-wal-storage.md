# Durable WAL publication with separate recovery support

On the local ext4 data volume, the median for the two durable writes fell from **47.51 to 5.36 ms** in the first pair and from **39.68 to 4.93 ms** in the reverse pair. The WAL path committed original recovery support first and published the event in a separate transaction. The experiment replayed exact, previously validated 256-object Stage 160 products at the storage seam. Core evaluation and response delivery were outside the interval. [Measurements](evidence/resident161/result.json.gz) · [Independent recheck](evidence/resident161/independent.json)

## Physical publication

| Run order | Storage | Support p50 (ms) | Event p50 (ms) | Combined p50/p95 (ms) |
| --- | --- | ---: | ---: | ---: |
| 1 | Separate files | 25.92 | 18.40 | 47.51/99.41 |
| 1 | SQLite WAL, FULL | 2.90 | 2.44 | 5.36/35.60 |
| 2 | SQLite WAL, FULL | 2.79 | 2.15 | 4.93/23.93 |
| 2 | Separate files | 19.96 | 19.00 | 39.68/75.97 |

Each arm used eight warmups and 32 measured operations after eight starting history steps. The file control executes the current physical sequence under a stable lock, with file sync, same-directory rename and directory sync for each document. The WAL candidate uses SQLite 3.54.0, locally pinned, with WAL mode, synchronous FULL, foreign keys active and a 1,000-page automatic checkpoint setting. The measured intervals include any automatic checkpoint that runs on a commit. Initialization and final close have separate timings. WAL recovery depends on the database and its associated WAL data until checkpoint. [Run profile](inputs/resident161/profile.json) · [SQLite WAL](https://sqlite.org/wal.html) · [SQLite synchronous settings](https://www.sqlite.org/pragma.html#pragma_synchronous)

The syscall probe marked one support write and one event write after initialization. The file path used two fsync calls and one rename for each write. The WAL path used one fdatasync on the WAL file for each transaction. This trace covers the two marked writes, outside startup, final close and a checkpoint. [Trace runner](inputs/resident161/trace_once.py) · [Syscall trace](evidence/resident161/syscalls.log.gz) · [Marked calls](evidence/resident161/independent.json)

## Recovery and comparison

All four arms matched the same 89 archived genesis, event and support files or database values. The WAL arms matched the exact values through independent database reopen after close. Four child process exits before or after a support or event commit recovered, respectively, nothing from the proposed operation, support alone, support alone, and support plus the exact event. With the same expected parent, two writer processes produced one application and one conflict. Missing support and a different original for a used operation ID were rejected. Repeating an identical support write succeeded. [Probe implementation](inputs/resident161/storage_probe.py) · [Independent recheck](evidence/resident161/independent.json)

The Lean model preserves prior event backing when retaining a new original. It proves that publication appends the exact event only from its exact parent with matching retained support. The independent roots check missing support and a competing writer. The model assumes atomic individual transactions and covers the ordering rule, while the native SQLite implementation and device power-loss behavior remain separate obligations. [Model](inputs/resident161/DurablePair.lean) · [Audit roots](inputs/resident161/DurablePairAudit.lean) · [Kernel audit](evidence/resident161/model-audit.stdout)

## Native integration contract

The integration seam is Journal's durable document storage. Keep Session's original support write before the existing commit attempt. Preserve the stable writer lock around resident refresh, native exact-parent and product validation, and durable publication. InMemoryBackend's existing commit callback is the point at which the alternate transport can persist the validated event before the in-memory state advances. The transport can keep the same canonical entry and operation bytes. Separate recovery methods and Store's existing exact retry continue to decide whether an original has been accepted. [Source binding](evidence/resident161/native-seam.json) · [Current Session](https://github.com/kallistoteles/behavior-ir-core/blob/29bc261f80842fdfe0000680573b19db0a382d52/crates/behavior-store/src/store/session.rs#L576) · [Current publication callback](https://github.com/kallistoteles/behavior-ir-core/blob/29bc261f80842fdfe0000680573b19db0a382d52/crates/behavior-store/src/memory.rs#L181)

Expose the alternate storage format explicitly on a fresh owned root. Validate the format marker before opening, refuse mixed formats and keep the existing file reader for existing roots. Verify writer connection settings, retain the shared action and migration operation ID namespace and charge the database and WAL to the same storage ceiling. Test original initialization, all recovery kinds, exact-parent conflicts, uncertain acknowledgments, profile and historical program changes, checkpoint pressure and full end-to-end comparisons before qualification. The full ext4 latency distribution, Rust integration, source correspondence and deployment qualification remain open. [Production storage contract](contracts/journal.md) · [Recovery contract](contracts/recovery.md)

The verified archive preserves the exact bytes and modes of 212 closed storage files. Its restoration manifest binds every entry. [Closed storage archive](evidence/resident161/closed-storage.tar.xz) · [Archive manifest](evidence/resident161/archive-manifest.json)

After verifying the published archive byte for byte, the closed probe directory was reclaimed. The data volume regained 87.52 MB. [Reclamation receipt](evidence/resident161/reclamation.json)


The Stage 160 external consumer passed. Its repository gate remains in progress. [Stage 160 CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48445042434) · [Hosted binding](evidence/resident161/hosted-status.json)

The production-readiness ledger remains at **15 of 52 tasks complete**. [Readiness ledger](readiness.md)
