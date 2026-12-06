# Core038 status 116 — decimal candidate through the Core crate

The decimal candidate from 115 has passed a scoped integration trial in a
separate build of the actual `behavior-core` crate. Each trial staged the 1,631
frozen inputs. Only `crates/behavior-core/src/decimal.rs` differs from the current
production source. The reviewable patch replaces the lexical checks and retains
the original numeric decoder call on the same input.
[Candidate patch](inputs/decimal-integration116.patch).

| Check | Result |
| --- | --- |
| Complete paired `admit` and `admit_wire` fixture observations | All 202 byte-match the retained original, with 97 admitted and 105 rejected |
| Existing native decimal and exact evaluation tests | 5 decimal and 5 exact evaluation tests pass |
| Existing read replay and migration admission tests | 10 read replay and 9 migration admission tests pass |
| Fresh 28-digit boundary mutant through Core admission | All three previously admitted cases reject with an invalid decimal literal |

The fixture comparison includes the complete admission reports and debug
representations of admitted modules. The targeted mutant input comes from three
existing fixtures in that same corpus. It uses the actual changed Core library
and a distinct probe executable.
[Commands, artifact identities and outputs](evidence/decimal-core-integration116.json).

The first mutant build reused the candidate library and executable despite the
second source path. The identity check caught it and the trial failed its
mutation step. The successful follow-up saved the exact candidate library and
required Cargo to rebuild the mutant with its own crate metadata. It checked the
actual source path, new library and executable hashes, and the three expected
rejections. A separate first launch of the scoped tests failed before execution
because it omitted the direct `sha2` link. The corrected test build uses the
exact saved candidate library and the SHA-2 artifact from its Cargo build.

Production still uses the original source. The 115 proof covers the lexical
rules under its UTF-8 representation premise. This trial adds finite behavior
evidence at the live Core APIs and selected read replay and migration paths.
Universal native correspondence, numeric decoding, the canonical production
gate, end-to-end performance and release validation remain open. There are 15
checked tasks and 37 open.
