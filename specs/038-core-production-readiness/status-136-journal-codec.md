# Journal publication and recovery

The native Journal writer could acknowledge a recovery record whose JSON exceeded the strict reader’s nesting limit. A fresh process then failed to reopen the acknowledged record. The writer now applies Core’s existing strict canonical-value check before staging the file, after its existing size and destination checks.

| Native check | Baseline | With the guard |
| --- | ---: | ---: |
| Acknowledged records that failed to reopen | 7 | 0 |
| Records rejected before file creation | 0 | 7 |
| Records reopened exactly | 10 | 10 |

The ten readable files had identical bytes in both builds. A separate regression failed on the original Store and passed with the guard. All 24 tests in the Journal integration harness passed against the guarded Store, built from the pinned Native954 source and dependencies. The added test covers both outcomes and checks that rejection leaves no file. [Baseline round trip](evidence/codec136-red/result.json) · [Guarded round trip](evidence/codec136-green/result.json) · [Original regression output](evidence/codec136-tests-red/codec-red.stdout.txt) · [Passing suite](evidence/codec136-tests-green/journal_backend.stdout.txt)

The original regression controller matched the expected test failure using a string that omitted the backticks Rust printed around `Ok`. The process exit code and retained output establish the failure. The passing suite’s admission calculation omitted an 815,929-byte retained fault-test directory. Including it in the recorded preflight still puts total temporary storage and projected growth below the existing cap. [Regression receipt](evidence/codec136-tests-red/result.json) · [Suite receipt](evidence/codec136-tests-green/result.json)

This closes the demonstrated writer/reader discrepancy for new publications. Historical data repair, complete source correspondence, release validation, and the 256-object end-to-end latency targets remain open. The guard has no new performance measurements.
