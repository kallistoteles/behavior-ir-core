# Journal publication checks on the release candidate

Candidate `42003d56d72d38ef83177634b52a956372626cd4`, tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010`.

| Path | Checked result |
| --- | --- |
| In-memory commit product | 18 normal exits cover ordinary and migration products, the original parent, the exact version/removal/reference inputs, and error precedence. |
| In-memory application | Four exits cover refusal, a moved head, publication error, and success. Only acknowledged publication reaches the version and removal updates, reference application, original record append, and final head update. |
| Journal lock and cache scope | Five lock exits and four cache exits preserve the regular-file check, pass the refreshed cache into the callback with both guards held, and reset the cache on returned error. |
| Journal commit adapter | Three checked forwarding bodies and two publication callback exits preserve the exact commit arguments and propagate the writer result. |
| Journal byte publication | Eight wrapper exits and thirteen writer exits cover destination checks, validation before staging, exclusive staging ownership, exact byte writes, file sync, rename and directory sync in order. A failure after ownership permits cleanup of the staging path. |

All seven controls were rejected, including a moved head reaching the callback,
a changed record product, a metadata error treated as absence, and reversed
rename operands. The native Journal suite passed all nine tests. A traced rerun
passed all nine again and counted 72 forced worker exits. The suite also covers
an uncertain response after rename and exact retry.

[Evidence archive](evidence/release-journal-publication/journal-publication-evidence.tar.xz) · [Checks and checksums](evidence/release-journal-publication/journal-publication-evidence.json)

Extract the evidence archive and run `python3 -B publication-replay/verify_publication.py`
from its root. Compare the output with `publication-replay/publication-checks.json`.
The archive binds the strict compiler captures to the exact source spans and
retains the native test receipts and process exit trace. The normal-return
checker models the named Rust collection, mutex, file and result operations.
Direct Aeneas translation stopped on each capture. Its receipts are included.

The source correspondence still needs the transition serialization and
refresh/replay bodies and the complete P1–P8 argument. Process-interruption
evidence comes from the test guest. Filesystem and storage survival must be
qualified under the intended deployment interruption model. [Production release decision](release-candidate.md)
