"""Publish the measured storage comparison and the native integration contract."""

import hashlib
import json
import sys

from storage_probe import HERE, data

TITLE = "status-161-durable-wal-storage.md"


def ms(ns):
    return f"{ns / 1e6:.2f}"


def main():
    base, hosted = json.loads(sys.argv[1])
    raw = base["content"].encode()
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest() == base["sha"]
    summary = json.loads(data(HERE / "independent.json"))
    measured = json.loads(data(HERE / "result.json"))
    archive = json.loads(data(HERE / "archive-manifest.json"))
    assert summary["stored_exact_reopen"] and summary["bound_archive_files"] == 89
    assert measured["status"] == "passed_diagnostic" and measured["sqlite"]["version"] == "3.54.0"
    assert archive["verified_roundtrip"] and archive["owner"] == measured["owned_directory"]
    table = [
        "| Run order | Storage | Support p50 (ms) | Event p50 (ms) | Combined p50/p95 (ms) |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for row in summary["quantiles"]:
        phase = row["latency"]
        seq = row["sequence"] + 1
        method = "Separate files" if row["arm"] == "files" else "SQLite WAL, FULL"
        table.append(f"| {seq} | {method} | {ms(phase['support_ns']['p50'])} | "
                     f"{ms(phase['event_ns']['p50'])} | {ms(phase['total_ns']['p50'])}/{ms(phase['total_ns']['p95'])} |")
    tables = "\n".join(table)
    [a, b, c, d] = summary["quantiles"]
    assert [row["arm"] for row in (a, b, c, d)] == ["files", "wal", "wal", "files"]
    samples = lambda row: ms(row["latency"]["total_ns"]["p50"])
    cleanup = ""
    receipt = HERE / "reclamation.json"
    if receipt.is_file():
        reclaimed = json.loads(data(receipt))
        assert reclaimed["archive"] == archive["archive"] and reclaimed["removed_files"] == archive["record_count"]
        megabytes = reclaimed["observed_net_reclaimed_bytes"] / 1e6
        cleanup = (f"\nAfter verifying the published archive byte for byte, the closed probe directory was reclaimed. "
                   f"The data volume regained {megabytes:.2f} MB. [Reclamation receipt](evidence/resident161/reclamation.json)\n")
    result = f"""# Durable WAL publication with separate recovery support

On the local ext4 data volume, the median for the two durable writes fell from **{samples(a)} to {samples(b)} ms** in the first pair and from **{samples(d)} to {samples(c)} ms** in the reverse pair. The WAL path committed original recovery support first and published the event in a separate transaction. The experiment replayed exact, previously validated 256-object Stage 160 products at the storage seam. Core evaluation and response delivery were outside the interval. [Measurements](evidence/resident161/result.json.gz) · [Independent recheck](evidence/resident161/independent.json)

## Physical publication

{tables}

Each arm used eight warmups and 32 measured operations after eight starting history steps. The file control executes the current physical sequence under a stable lock, with file sync, same-directory rename and directory sync for each document. The WAL candidate uses SQLite 3.54.0, locally pinned, with WAL mode, synchronous FULL, foreign keys active and a 1,000-page automatic checkpoint setting. The measured intervals include any automatic checkpoint that runs on a commit. Initialization and final close have separate timings. WAL recovery depends on the database and its associated WAL data until checkpoint. [Run profile](inputs/resident161/profile.json) · [SQLite WAL](https://sqlite.org/wal.html) · [SQLite synchronous settings](https://www.sqlite.org/pragma.html#pragma_synchronous)

The syscall probe marked one support write and one event write after initialization. The file path used two fsync calls and one rename for each write. The WAL path used one fdatasync on the WAL file for each transaction. This trace covers the two marked writes, outside startup, final close and a checkpoint. [Trace runner](inputs/resident161/trace_once.py) · [Syscall trace](evidence/resident161/syscalls.log.gz) · [Marked calls](evidence/resident161/independent.json)

## Recovery and comparison

All four arms matched the same 89 archived genesis, event and support files or database values. The WAL arms matched the exact values through independent database reopen after close. Four child process exits before or after a support or event commit recovered, respectively, nothing from the proposed operation, support alone, support alone, and support plus the exact event. With the same expected parent, two writer processes produced one application and one conflict. Missing support and a different original for a used operation ID were rejected. Repeating an identical support write succeeded. [Probe implementation](inputs/resident161/storage_probe.py) · [Independent recheck](evidence/resident161/independent.json)

The Lean model preserves prior event backing when retaining a new original. It proves that publication appends the exact event only from its exact parent with matching retained support. The independent roots check missing support and a competing writer. The model assumes atomic individual transactions and covers the ordering rule, while the native SQLite implementation and device power-loss behavior remain separate obligations. [Model](inputs/resident161/DurablePair.lean) · [Audit roots](inputs/resident161/DurablePairAudit.lean) · [Kernel audit](evidence/resident161/model-audit.stdout)

## Native integration contract

The integration seam is Journal's durable document storage. Keep Session's original support write before the existing commit attempt. Preserve the stable writer lock around resident refresh, native exact-parent and product validation, and durable publication. InMemoryBackend's existing commit callback is the point at which the alternate transport can persist the validated event before the in-memory state advances. The transport can keep the same canonical entry and operation bytes. Separate recovery methods and Store's existing exact retry continue to decide whether an original has been accepted. [Source binding](evidence/resident161/native-seam.json) · [Current Session](https://github.com/kallistoteles/behavior-ir-core/blob/29bc261f80842fdfe0000680573b19db0a382d52/crates/behavior-store/src/store/session.rs#L576) · [Current publication callback](https://github.com/kallistoteles/behavior-ir-core/blob/29bc261f80842fdfe0000680573b19db0a382d52/crates/behavior-store/src/memory.rs#L181)

Expose the alternate storage format explicitly on a fresh owned root. Validate the format marker before opening, refuse mixed formats and keep the existing file reader for existing roots. Verify writer connection settings, retain the shared action and migration operation ID namespace and charge the database and WAL to the same storage ceiling. Test original initialization, all recovery kinds, exact-parent conflicts, uncertain acknowledgments, profile and historical program changes, checkpoint pressure and full end-to-end comparisons before qualification. The full ext4 latency distribution, Rust integration, source correspondence and deployment qualification remain open. [Production storage contract](contracts/journal.md) · [Recovery contract](contracts/recovery.md)

The verified archive preserves the exact bytes and modes of {archive['record_count']} closed storage files. Its restoration manifest binds every entry. [Closed storage archive](evidence/resident161/closed-storage.tar.xz) · [Archive manifest](evidence/resident161/archive-manifest.json)
{cleanup}

{hosted['sentence']} [Stage 160 CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48445042434) · [Hosted binding](evidence/resident161/hosted-status.json)

The production-readiness ledger remains at **15 of 52 tasks complete**. [Readiness ledger](readiness.md)
"""
    (HERE / TITLE).write_text(result)
    (HERE / "hosted-status.json").write_text(json.dumps(hosted, indent=2) + "\n")
    readiness = base["content"]
    matrix = "## Current requirement matrix"
    assert readiness.count(matrix) == 1
    brief = (f"Stage 161 tests a SQLite WAL transport at the Journal storage seam with separate FULL-synchronous "
             f"support and event commits. In paired ext4 runs, physical publication medians changed from {samples(a)} "
             f"to {samples(b)} ms and from {samples(d)} to {samples(c)} ms. All stored bytes, real process-exit "
             f"controls and the competing-writer outcome match the stated scope. Native integration and complete "
             f"ext4 qualification remain open. [Durable WAL storage]({TITLE})")
    (HERE / "readiness.md").write_text(readiness.replace(matrix, brief + "\n\n" + matrix))


if __name__ == "__main__":
    main()
