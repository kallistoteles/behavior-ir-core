# Status 134 — Journal integration and process-interruption validation

2026-12-07 · The cumulative 133 candidate, which includes the 130 replay and 132 candidate reuse changes, passes the existing Journal integration suite and a separate process-interruption suite. The production-readiness assessment remains open at **15 tasks complete and 37 open**.

## Native integration suite

All **23 unchanged Journal integration tests passed** on Linux x86_64, kernel 6.18.55, ext4 on /dev/vda2. They linked the exact staged Core, Verify and Store release libraries produced in 133. The independent watcher opened a new process group for each command, checked closure and retained native input, output and executable identities. The production source closure still matched all 1,631 Native954 files.

Cases include two actual competing writers, refusal before publication of malformed commit products, stale or substituted recovery material, authenticated context, the original diagnostics across source-location changes, old-support compatibility, and exact action, refusal and migration responses after reopening. [Integration output](evidence/journal134-summary/journal.stdout.txt) · [Native receipt](evidence/journal134-summary/journal.json.gz)

## Process-interruption suite

The original Journal unit source supplies the six selected tests and their shared setup. The external harness changes crate qualification and embedded-file paths. Its isolated Store library enables the existing boundary hook with a test-only configuration. The source frame verifies that this library change touches only that configuration guard. The original 133 binary had the hook disabled. Running the same harness against it reproduced the intended negative control at the first operation boundary, with child exit 0 where the test expected exit 86.

| Fault suite group | Performed cases |
| --- | ---: |
| Creation and transition publication | 18 process exits |
| Action recovery support and transition publication | 18 process exits |
| Migration recovery support and transition publication, both history formats | 36 process exits |
| Injected operational errors before or after a possible acceptance | 4 failures |

All six tests passed, including the inventory of nine actual boundary positions. The tests inspect what a new process observes, preserve the original operation response, recover uncertain acceptance by an exact retry, and check that the retry does not append another history event. The comparison by child status is repeated in each case. The results apply to the observed process-interruption model and the named host premises. Device power-loss qualification, actual-source P5/P6/P7, final integration and whole-product acceptance remain open. [Passing fault output](evidence/journal134-summary/fault-enabled.stdout.txt) · [Disabled-hook control](evidence/journal134-summary/fault-disabled.stdout.txt) · [Fault receipt](evidence/journal134-summary/fault.json.gz)

## Prospective bounds and custody

Phase 84 adds 7,200 seconds to the existing cumulative engineering window. The previous window had expired. The original boot, clock, repair allowance and physical resource profile are recorded, and the six selector controls passed after the expected unknown-phase failure. This was an administrative admission. The native workloads were admitted separately against observed storage and free-space bounds. [Phase 84 admission](evidence/allocation-phase84-admission001.json)

The regular suite used 17,755,384 sampled temporary bytes against a 56 MiB admission. The fault suite used 34,780,838 sampled temporary bytes against 58 MiB. Both used one logical CPU. The earlier failed-link scope remains documented. Its 34 files were archived, reread and checked against the exact originals before 54,894,023 bytes of duplicate scratch data were retired. The old 130 Core binary was also verified against its existing archive before its tmpfs copy was retired. Exact staged 133 and fault-suite binaries are available in a local verified archive. Production remains on Native954. The next latency claim still requires the complete frozen lifecycle and latency matrix on the actual candidate release. [Stopped-build custody](evidence/journal134-summary/stopped-link-custody.json) · [Native binary custody](evidence/journal134-summary/binaries.json)
