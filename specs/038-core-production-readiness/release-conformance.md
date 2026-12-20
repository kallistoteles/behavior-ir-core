# Public conformance of the frozen Core release

The CLI built from `42003d56d72d38ef83177634b52a956372626cd4` matched the
published v0.16.0 CLI in **433 cases**. The baseline uses the official Linux
release binary at commit `63a8c164523275e06ac1d7dc5330db4a899c9d99`.
The two executables have separately verified checksums.
[Published v0.16.0 baseline](https://github.com/kallistoteles/behavior-ir-core/releases/tag/v0.16.0)

The comparison checked exit status, complete stdout and stderr, any emitted
read record, and complete replay results. It froze 507 input files from the
candidate. The cases include all 106 immutable compatibility archive entries,
the fresh invocation fixture directory and its historical replay records, valid
and invalid wire modules, read and intent inputs, migration admission, command receipts,
and 30 verifier runs. An offline verifier rechecks the retained bytes and
rejects three controls covering a changed reply, changed exit, and missing
diagnostic stream.

Both binaries also passed the repository's existing invocation and
resulting-state expectation checks. The independent binding corpus reproduced all
ten full expected records from each binary. The original CLI comparison exposed
two mistakes in its checker. Version identifiers and schema hashes are plain
text, and the migration error goldens require diagnostic codes. The corrected
run checks those formats and preserves the full diagnostic bytes in both arms.

## Exact source inventory

The refreshed inventory binds **71 Rust files, 19 schemas and 15 semantic
and interface families** to release tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010`. It includes both invocation
owners. All 70 source paths from the optimized Core, Store and Verify compiler
receipts match the inventory. The optional validation-work module is the
remaining catalog entry. [Release source inventory](coverage-release-candidate.json.gz)

The comparison establishes compatibility for the frozen fixture cases.
Complete per-construct behavior and Safety comparisons, and whole-source
correspondence for the release, remain open. [Task ledger and acceptance criteria](tasks.md)

Verify the archived evidence with the [offline checker](evidence/release-conformance/verify_evidence.py)
and the release source inventory.

```sh
python3 -B verify_evidence.py release-conformance-evidence.tar.xz coverage-release-candidate.json.gz
```

[Evidence archive](evidence/release-conformance/release-conformance-evidence.tar.xz) · [Results and checksums](evidence/release-conformance/release-conformance-evidence.json)
