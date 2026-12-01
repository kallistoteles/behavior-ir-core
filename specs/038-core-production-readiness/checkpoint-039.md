# Checkpoint039 — measured record copying and reading

**One real history-record clone costs approximately1ms in this experiment. There is no measured basis here for replacing the storage interface with shared ownership.** Complete product readiness remains open. This checkpoint changes no native implementation, identity, format, trust or finality contract.

The [prospective plan](inputs/record-components-001.json) freezes the actual121,163-byte journal entry at position10 from checkpoint038's normal256-object/history8 cohort. Each component has8 warmups and128 recorded repetitions in one fixed-order process. These are repeated single-record observations, not independent transition cohorts or product latency quantiles.

| Component, including disposal where applicable | Median |
|---|---:|
| Complete record clone | 1.070 ms |
| Full equality against an independent clone | 0.127 ms |
| Record to JSON value | 1.289 ms |
| JSON entry parse and typed record extraction | 2.054 ms |
| Warm actual journal record read | 1.000 ms |
| Warm actual journal head read | 0.013 ms |
| Direct record hash with validation | 20.974 ms |

The last row needs particular care: direct `TransitionRecord::hash()` calls complete candidate reconstruction **outside Store's private document scope and candidate memo**. It therefore does not measure hashing inside an established Session. The decoder row covers JSON-value parsing and typed record extraction, not the complete native journal adoption protocol. Opening/reconstructing the journal is outside the warmed per-call intervals. No individual row establishes its total contribution to an endpoint.

The auxiliary executables link the exact libraries selected by checkpoint038's retained compiler command. Their49-library identity superset and temporary instrumented build source are recorded explicitly. Normal restored product source is not misrepresented as those libraries' compiled source. Timing instrumentation, allocator/cache state, scheduling and fixed operation order limit inference; results are wall durations rather than CPU measurements.

Five controls pass: exact retained-record roundtrip/identity, wrong expected position, wrong expected identity, altered physical versions with old identity and unknown record fields. The initial missing-subject-module compilation is retained as an API red, not a semantic product defect. The entire journal file inventory, bytes and modes remain unchanged; all1,627 native source inputs and declared normal application identities still match native quality014. Its existing full native gate remains current.

The [result index](evidence/record-components-001.json) binds all three closed supervised runs, raw sample arrays, full auxiliary source/binaries/logs and [verified standard archive](evidence/record-components-pilot-001/manifest.json). Qualified cleanup116 shares88 identical monitor copies from closed source-unchanged trees, reclaiming4,430,800 apparent unique-inode bytes while preserving every logical path, byte and mode. No protected parameter artifact or unique failed MIR is accessed.

The full goal remains active. All-language/native/P1–P8/Safety correspondence, complete operation and lifecycle costs, the50/100ms target and independent release remain required. This result avoids an unsupported copying-focused redesign; it does not close those requirements.
