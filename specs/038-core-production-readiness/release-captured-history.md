# Captured history and retained record reuse

The release candidate checks a requested history coordinate against the captured
head. At a positive position it acquires the requested record and checks its kind,
position, and result. The first record must name the exact original store identity.
A later record must name the exact preceding record, which is read from the backend
at the corresponding position. A lookup at the captured head also requires the
expected state and record identity. Position zero uses the validated original seed
when held by the Store and the persisted original version on the legacy route.

| Check | Result |
| --- | --- |
| Captured history lookup | The compiled normal control flow reaches 144 blocks. Nineteen refusal destinations cannot reach the single success site. Six changed checks were rejected. |
| Retained record matching | All three matching predicates require the same immutable record owner or complete record equality. The derived equality forwards checks for all 16 top-level record fields. |
| Cache behavior | A matching entry permits reuse of a successful kind check and supplies the exact retained record identity. Cold and unmatched routes invoke the corresponding canonical operation. Insertion checks for existing matches and evicts the oldest entry at capacity. Four changed checks were rejected. |
| Native tests | 31 default test executions passed across history integrity, identity reuse, and archived profiles. Another 10 passed with the validation counters enabled, including the feature-only counter test. |

The archive binds these checks to source commit
`42003d56d72d38ef83177634b52a956372626cd4` and tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010`. It includes the selected compiler
output, source and compiler checksums, and native test receipts. Extract the
archive and run `python3 -B native-writer/verify_captured_history.py` and
`python3 -B native-writer/verify_retained_history.py` from the extracted directory.
[Evidence archive](evidence/release-captured-history/captured-history-evidence.tar.xz) · [Checks and checksums](evidence/release-captured-history/captured-history-evidence.json)

The checks rely on the named canonical record operations, the nested field
comparisons, and the backend's immutable record acquisition contract. The cache
also relies on the call sites supplying the canonical identity for a newly
accepted record. The result covers the selected lookup and reuse paths. Full
archived-history replay, whole-source correspondence and deployment qualification
remain release obligations. [Current release assessment](readiness.md)
