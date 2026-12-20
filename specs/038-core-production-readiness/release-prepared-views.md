# Prepared view checks on the Core release candidate

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4` and
tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. These checks extend the
[Store snapshot reuse evidence](release-snapshot-reuse.md) to the contents
of the prepared views. The candidate runs the existing implementation.

The optimized compiler capture checks these paths.

| Path | Checked behavior |
| --- | --- |
| Apply a prepared child | Require the parent epoch. Remove templates for changed keys before installing typed views and incoming templates. Rotate the epoch after the changes. |
| Issue a prospective child | Require the ordinary transition to return `ALLOW` and supply the matching prepared parent and output slot. Refuse prepared children with removals. |
| Run child rules | Merge parent and created keys by the compiled ordering comparison. Use a retained template only for an unbound row with a template and a successful initialization. Respect preflight refusal. |
| Evaluate direct selected count | Take the prepared count route only for a direct selection with zero removals. Preserve the required membership observation and reject duplicate creations and arithmetic overflow. Use ordinary member evaluation on the fallback route. |

The checker rejected eight altered captures. The controls covered wrong and
retained epochs, removals, stale templates, templates on changed rows, missing
membership observations, overlapping creation and failed row preflight.

A fresh Lean kernel checked four separate model results. Merging sorted rows
preserves the canonical order. Under the bounded addition premise, the old
selected count plus accepted additions equals the count over the merged rows.
Edited rows select the replacement template, and positive existence
observations remain true under additions. The replay checked eight examples
and rejected a substituted proof.

Fifty-seven optimized native test executions passed with zero ignored. They
include the prepared-view suite in two configurations, with three additional
tests in the validation-work configuration, and the Store reuse, commit fault
and command history suites. The Store integration suite includes exact
comparison with the ordinary path, repeated edits, and provider fallback.

The model assumes exact container order and membership, well-formed prepared
parent views and consistent interpretation of row values and observation
payloads. The packet checks the listed compiled routes and leaves the
complete native dependency and view relation and its composition with
language and Store semantics open. See [P3 and the release requirements](contracts/correspondence.md).

## Reproduce the checks

Verify the archive against the manifest and extract it into a new directory.
Run the checker with Python assertions enabled. Use Lean 4.36.0-rc2 with the
compiler commit in the manifest.

```sh
python3 -B native/verify_views.py
python3 -B native/lean/reproduce.py --lean /path/to/lean
```

The packet contains the compiler invocation and native test receipts. With
the restored candidate and pinned runtime available, `native/acquire.py`
and `native/retest_views.py` repeat those steps. The manifest binds the full
compiler output, the archived extracts and the eight source paths.

[Evidence manifest](evidence/release-prepared-views/prepared-views-evidence.json) · [Replay archive](evidence/release-prepared-views/prepared-views-evidence.tar.xz)
