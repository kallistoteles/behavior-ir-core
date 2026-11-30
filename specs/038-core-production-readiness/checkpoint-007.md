# Checkpoint007 — original diagnostic recovery and fail-before-publication

Durable action recovery now retains original program provenance and detached diagnostics in a separately versioned v2 host record. Actual Core replay preserves reproduced diagnostics, including intent metadata. Reopening under a semantically equal module with moved source locations restores the original diagnostics. Existing Core/history/command identities are unchanged; v1 semantic recovery remains compatible with its original provenance limitation.

Three real counterexamples were observed before their fixes: Core replay dropped read diagnostics, journal restart dropped action diagnostics, and a valid native-builder program could commit despite an unreadable retained program representation. Capture now actually checks exact reconstruction before support publication or Store acceptance. A reconstruction failure stays Prepared and creates no support/event. This avoids accepted but unrecoverable responses; full durable coverage of those builder representations remains open.

Twenty-six applicable Core checks and40 final Store checks pass (36 protocol/backend tests plus four journal process suites), with explicit unchanged-source applicability for the Core suite. Scoped Clippy/format and the147-item facade pass. Altered/missing/foreign provenance, legacy support, signed contexts, duplicates, later writers, uncertainty and performed process interruption paths are covered. [The source-bound summary](evidence/operation-provenance-001.json) retains every failed setup, real red control, resource stop and corrected check.

The full canonical005 attempt passed inventory/format/Clippy but was deliberately stopped during test compilation at1053 seconds because the remaining fixed budget could not accommodate the historical1006-second test runtime. The unchanged budget and interruption receipt are retained. Separate no-run preparation completed; it is not full quality acceptance, and a later Store-only preflight fix requires final-source validation. T033 remains open.

[The operations runbook](../../docs/production.md) documents deployment inputs, writer/root ownership, uncertainty, delivery, retention and quiescent backup/restore. T035 is complete. Whole-Core native correspondence, full observation/read/refusal/migration composition, final QA/reproduction and endpoint performance remain open. The goal is not complete.

Qualified deduplication reclaimed4482228 bytes of identical closed snapshot/proof payloads while preserving every path, content hash and byte. No unique historical source/evidence or protected artifact was removed.

Final inventory follow-up: the first collection stopped before execution on the evidence quota. Fourteen closed, published source subjects were losslessly archived with byte/hash/decompression verification (see evidence/ARCHIVE.md), reclaiming2651812 bytes without losing unique evidence. The second collection passed, and current catalog/document hashes were corrected in a follow-up commit. The interrupted collection is not a pass.

The four journal process suites were rerun successfully on the final implementation in provenance-process-final001. The published runtime increment is b529897d; its stale inventory/document metadata was corrected after final002 collection and check003 validation. Full canonical validation remains open.
