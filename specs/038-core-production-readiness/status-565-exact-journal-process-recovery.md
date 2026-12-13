# Stage 565 — Exact-source Journal process recovery

The Stage 553 baseline and Stage 556 single-normalization trial each passed nine Journal unit tests and 28 Journal integration tests on the guest's ext4 filesystem. Independent syscall tracing observed 72 forced worker exits and four injected error returns for each of the two separately built test executables.

The local test roots were on `/data`, an ext4 mount backed by `/dev/vdb` in the guest. The release-profile tests use the published Linux Journal and its built-in test-only process exit and error hooks. No Rust code was edited for the trial. The locked toolchain built commit `5be69936189cdb58a855503d3593af4ab3896f8d` for the baseline and `307a640cf02fc4e602cca590767e23d086cd6058` for the candidate. The same Journal implementation and interruption assertions are present in both trees.

The suites cover initial publication, action and migration publication, competing writers, retained original responses, uncertain acknowledgement and retry without appending a duplicate event. The process matrix checks nine staging and publication boundaries. The syscall witness counts distinguish exits with status 86 and returned injected errors with status 87. The native assertions establish which case reached each boundary and check the corresponding recovery behavior. Both test roots were empty at the end of their suites.

These runs exercise the same action normalization change measured in [Stage 556](status-556-one-action-normalization.md) under the Journal's recovery assertions. The previous performance decision still applies. Device power-loss behavior and the full durable latency contract on the intended deployment remain open.

The [evidence packet](evidence/journal-process-recovery565/archive-index.json) contains the exact source records and binary identities, bounded commands, native test logs and independent exit traces. Run `python3 -B verify_packet.py` from that directory to recompute the witness counts and check the bindings.
