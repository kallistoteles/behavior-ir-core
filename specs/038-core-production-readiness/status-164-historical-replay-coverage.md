# Stage 164 · Historical replay coverage

The file-backed Stage 160 subject passed 232 native checks. The archived compatibility run covers read and invocation evidence from all five supported wire versions, historical action decisions, current action and command replay, and Store history across migrations. The pre-existing 10,000-transition migration stress test remains ignored in this suite. [Native source](https://github.com/kallistoteles/behavior-ir-core/tree/29bc261f80842fdfe0000680573b19db0a382d52)

| Reviewed evidence | Executed scope |
| --- | ---: |
| Core018 supported read and invocation boundaries | 24 |
| Core018 required named checks across those boundaries | 468 |
| Core018 required unsupported cases | 58 |
| Core022 inherited checks traced to the Core018 runs | 526 |
| Core022 cells run by the actual replay example | 38 |
| Core022 cases with branch-specific runtime markers | 85 |
| Core022 cells linked to named passing tests in the reviewed matrix | 119 |
| Core022 protocol controls | 18 |

The ledger links each named test to the exact source blob, binary and output. It distinguishes direct runner outcomes and branch markers from reviewed attribution to a passing test. The 19 inapplicable entries in the Core022 manifest have no passing result assigned. All 361 entries in the two capture checksum inventories match the preserved bytes. [Case ledger](evidence/resident164/coverage.json.gz) · [Exact native inputs](evidence/resident164/native-inputs.json.gz)

The two unmodified replay examples ran twice. Independent stock checkers accepted the exact outputs and their claimed identities. Tests also compare the canonical Store state before and after replay. The actual consumer test links only the public Engine facade and serde_json. The checker and parent-hook controls exercised missing, extra and duplicate cases, wrong identities, changed fixture bytes, unequal executions and failure propagation. Three legacy controls reached the intended rejection point. The legacy hook uses its exact captured parent source. The checker input-discrimination tests use the stock mock lane, and the runner lane uses the real prebuilt driver binaries.

The first current-record run could not start the schema interpreter in the sandbox. The same binary passed all seven tests with the pinned interpreter and schema mounted. The first migration process ended at its resource bound during the tampering property. The same binary passed its three active tests in about 187 seconds under the separate retry profile. The failed streams and both profiles are preserved. [Run and retry archive](evidence/resident164/reproduction.tar.gz)

This closes the evidence gap for the reviewed historical replay corpora on the tested source. Complete T016 and T047 still require the other language and operation families, exact Safety outcomes and applicable actual-source correspondence. The complete production ledger remains at 15 of 52 tasks complete. The run reused the pinned native libraries on tmpfs and did not exercise the final physical release or latency qualification.
