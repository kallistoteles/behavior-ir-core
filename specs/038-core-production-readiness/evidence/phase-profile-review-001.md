# Read-only review of phase diagnosis and restoration controls

Fixed point: `17fe192bd969ed5dc16688c7e8abdd81048445c4`. HEAD remained that commit during review. The changes were uncommitted; tracked run.py changes were reviewed against the fixed point, and new untracked controls were read in full. Two fresh-context agents reviewed the axes separately under the applied code-review skill. Reviewers performed no edits, executions, builds, tests, executable hashing or archive expansion.

## Standards — initial findings

Two hard findings were reported. Directory enumeration and `unique.items()` in phase_profile_io.py made retained evidence-index order depend on filesystem iteration, contrary to Constitution IV. The source-frame/restoration and trace-parsing logic lacked unit tests required by Constitution III. No product API, persistence format, cache or semantic-authority violation was found; the native instrumentation had already been restored exactly.

## Standards — correction recheck

Both findings are resolved. Directory enumeration and copying are sorted, and ordered_payload_index sorts filenames independently of insertion order. Source and I/O controllers call extracted pure helpers. Thirteen positive and refusal tests cover exact/changed/ambiguous frames, changed source/mode/backup, scope of source inputs, required closure gates, actual trace attribution, missing staging sync, failed/unparsed calls, foreign/traversal paths and filename permutations.

The retained red002 run demonstrates a genuine ordering failure; green001 records all thirteen passes, exit0, no quota stop, empty tree/group, no killed leftovers and unchanged native source. Exact previously executed controller versions and the unsorted red helper are preserved separately. Historical results retain their original meaning. **Current Standards findings: zero.** No new baseline smell finding beyond the earlier acknowledged frozen-controller duplication.

## Spec — initial review

No findings. Temporary instrumentation binds the actual compiled variant; all eight native files are restored exactly before measurements. All eighteen non-timing originals and both actual cold restarts match. Retention covers124 files and79 payloads. The I/O index identifies40 syncs and13 renames, including twelve measured barriers. Nested inclusive areas are not added; two observations establish neither product quantiles nor causal/SLO claims. Every durability barrier is preserved. FR-012, FR-004 and whole-product readiness remain open and are explicitly acknowledged.

## Spec — correction recheck

No additional findings. The pure helpers strengthen closure, inverse-frame, restoration and trace checks and deterministic ordering without changing native behavior, barriers, measurement scope or readiness claims. Preserved controller digests match the original source/restoration and I/O indices. Red002 records thirteen tests with one genuine failure; green001 records thirteen passes. The separate replay and deterministic filename projection remain distinguishable from original measured outcomes. **Current Spec findings: zero.**

Primary-agent note: the tested helper replays the retained raw trace and inverse source frame exactly. A separate sorted file projection binds its original index by hash; the original observation index is preserved. These reviews supplement executed controls and do not establish native/P1–P8, full performance or independent release acceptance.
