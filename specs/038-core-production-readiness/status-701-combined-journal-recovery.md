# Journal interruption and recovery on the combined candidate

The exact `6913f619654afcaf8783ce6852f19f547fb37020` candidate passed nine Journal process tests and 28 Journal integration tests on guest ext4. An independent syscall trace matches all 72 forced worker exits and four injected error returns. The test binary build uses the same source commit and locked release toolchain as the candidate that passed the repository gates and all five 65 ms p95 cells.

The retained suites exercise exact reply recovery, support and event publication, uncertainty and retry, and concurrent writer behavior. Deployment-device power-loss qualification and full production proof obligations remain open.

The initial static packaging run stopped before compilation. Its exact source checkout contained the selected commit and files, and Git attempted to traverse an unavailable parent while determining the reproducible build timestamp. A retry in two fresh, explicitly shallow checkouts preserves the selected commit, source tree and timestamp. Package reproducibility is still being verified.

[Same-source latency results](status-700-combined-resident-latency.md) · [Evidence manifest](evidence/combined-recovery701/archive-index.json) · [Packet verifier](evidence/combined-recovery701/verify_packet.py) · [Production readiness assessment](readiness.md)
