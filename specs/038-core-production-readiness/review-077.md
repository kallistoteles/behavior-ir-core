# Review 077 — diagnosis and bounded evidence retention

Fixed base: `69477c371f01c26fb270249b267bf6403d982f2f`. Production Rust is unchanged. Reviewers performed read-only AI source review; these reviews are not independent release reproduction.

## Spec

`/root/profile077_storage_spec` initially found two material gaps in the broad storage-sharing proposal: producer closure was asserted rather than established, and apply could replace metadata changed after planning. That proposal was rejected before apply and retained privately. The narrower recorder-snapshot helper names 18 terminal producers, pins their receipt/source-after hashes, requires standalone inode groups, verifies all bytes against the unchanged reviewed recorder source, and rechecks identity/link membership/mode/owner/mtime immediately before mutation. The reviewer found no remaining material FR-013 issue. The exclusive-writer premise and restoration requirements remain explicit.

The final diagnosis review found no material FR-011–014 defect. Publication syncs are distinct from later direct record-read syncs, complete observations remain retained, failed analysis stays failed, and reports keep the cold two-operation and source/build limitations. Complete artifact reconstruction precedes copying, and the separate publisher checks actual storage headroom and source identity.

## Standards

`/root/profile077_storage_standards` agreed that the broad storage proposal lacked eligibility/fresh-metadata checks and identified nested tuple naming as a material auditability concern. The explicit narrow helper uses one named check function and producer-bound records; its final recheck found no remaining custody issue. Four actual guard controls passed before sharing.

The artifact review found one schema-discrimination gap: Boolean True was accepted as an exit-1 status. The new negative control genuinely failed, the checker now requires an integer status, and all four public controls pass. A prior Boolean-warmup discriminator similarly failed before repair. The reviewer otherwise found no material custody/scope issue. Exact sources and logs remain in the private control transport; current checker and tests are published with the feature.

## Performed checks and limits

Two original collectors retain exit1: an intended latency red and an initial parser-analysis failure. Their Native commands, independent original checks and recoveries all exited0. The parser's two actual-trace controls genuinely fail against the historical parser and pass after the observation-directory and direct-read classification repair. Public-only checking reconstructs six complete original pairs,22 exact cross-trace files and three actual recoveries, recomputes classifications/quantiles/sums and preserves original failed receipts.

Phase52 has six direct bounded chain/tamper/clock/expiry controls. No physical/per-run cap changed. None of these checks closes whole-source P1–P8, full-language/lifecycle/performance acceptance or independent release reproduction. No task checkbox was promoted.

## Publication recheck

The same Spec/Standards reviewers found and resolved two prepublication issues: the barrier still named the historical restoration helper, and reserve filters omitted the protected MIR basename. The final controller rejects all protected basenames before access and retains the actual077 helper plus a private copy/hash before any unlink. Both reviewers report no remaining material custody issue. They reviewed source only.

Four isolated actual-index controls pass for feature-only publication. An initial missing-Path fixture error remains a setup failure. The restoration function is structurally identical to the already tested076 function; its standalone entry point targets077. Separate cache/tmp peak guards and exact data-floor/restoration/tree budgets remain in force. Only immutable private index backups share storage; every name and opaque byte is retained. The closed derived004 index is fully backed up before its private reuse, and unrelated real staging remains outside the publication's owned paths.
