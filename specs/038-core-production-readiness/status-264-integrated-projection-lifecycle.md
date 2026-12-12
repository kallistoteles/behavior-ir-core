# Stage 264 — Integrated projection recovery and lifecycle

The integrated release candidate `ae316a7ae4d1e1a6d19cdbce369498aabdff9095` recovered the original response byte for byte in all 16 fresh-process restarts and preserved all journal names and bytes. The exact prefix, response, and observation manifest for each case agree with the previously published reference. [Audit](evidence/integrated-projection-lifecycle264/audit.json) · [Raw receipts](evidence/integrated-projection-lifecycle264/archive-index.json)

| Objects | Initial events | After 1 (s) | After 8 (s) | After 32 (s) | After 128 (s) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 0.055 | 0.082 | 0.176 | 0.569 |
| 2 | 128 | 0.530 | 0.553 | 0.656 | 1.047 |
| 256 | 8 | 1.026 | 1.526 | 3.068 | 9.171 |
| 256 | 128 | 8.719 | 9.241 | 10.749 | 16.988 |

Each value is one fresh process on guest ext4 with the filesystem page cache in its normal state. The independent audit also records establishment, contiguous operation sums, journal size, and peak RSS. The resident latency criterion applies to operations after warmup. [Resident qualification](status-262-integrated-projection-release-validation.md)

All 16 lifecycle executions returned the expected outcomes. The controls cover competing writers, preserving accepted replies through failed write or flush, exact recovery after process abort, program and policy invalidation, and reopening an earlier release's journal. The membership scenarios match 48 complete reference observations.

Run `python3 verify_archive.py /path/to/behavior-ir-core` from the evidence directory to recompute both audits from the captured receipts and published Git baselines. [Archive verifier](evidence/integrated-projection-lifecycle264/verify_archive.py)

The evidence covers the local guest. Physical device qualification and whole-source mathematical correspondence remain open. [Production-readiness ledger](readiness.md)
