# Stage 620 — Process recovery on the linted decoder release

The exact Rust tree that passed the 13 quality gates and all five resident latency cohorts has now passed the Journal process-recovery suite on the same ext4 guest. The release build used the published locked toolchain. The test binary ran nine Journal unit tests and 28 integration tests. An independent syscall trace confirmed 72 forced worker exits and four injected error returns. [Qualified tree and latency results](status-610-linted-decoder-qualification.md)

The native tests check initial publication, action and migration publication, competing writers, retained original responses, uncertain acknowledgement and retry without appending another event. The existing suite exercises nine publication boundaries. Its private scratch root was empty after the run. [Earlier exact-source recovery comparison](status-565-exact-journal-process-recovery.md)

Process recovery, canonical quality and guest latency now have evidence on the same exact tree. Qualification through a device power loss in the intended deployment and full source correspondence remain open. [Evidence index](evidence/linted-journal-recovery620/archive-index.json)
