# Store migration publication on the frozen candidate

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4` and
tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. The two strict compiler
captures bind `commit_prepared_migration` and `commit_migration_outcome`
to their exact released Rust bodies. [Release candidate](release-candidate.md) · [Migration restart](release-migration-restart.md)

| Store route | Checked behavior |
| --- | --- |
| Archived reconciliation | Reproduce the migration against its original parent and time. Require the complete original event and the identity recorded at its historical position. The trusted route also checks the archived evidence, context, authorization and bundle identity. Both routes return an existing receipt without calling the publication helper. |
| Fresh publication | Reproduce the original candidate, derive full current history from the read head and require equality with the complete prepared parent. Pass that same checked head and exact original products to the publication helper. The trusted route forwards the exact authorized context, while the legacy route enforces the existing governance restriction. |
| Backend compare-and-swap | Supply the original predecessor record, complete generated versions, reference changes, event and successor head. An applied CAS returns a new receipt. A moved head reloads the actual head and reports a conflict against the original parent. A backend failure returns through the documented error conversion. |

The checker walked 133 abstract prepared-migration paths and five CAS paths.
Nine abstract paths contradict the separately checked historical-candidate
predicate. Seven altered guards or arguments were rejected. Three Lean roots
checked the five-outcome CAS partition in a fresh kernel. A substituted proof
was rejected. All 130 native tests passed across six suites, including
cooperating-writer, lost-acknowledgement and mismatched-physical-result tests.

The strict Rust captures succeeded. Direct Aeneas translation yielded no Lean
output for these scopes. The checker reads the Rust IR directly and retains the
contracts of candidate construction, archive and product derivation,
authorization APIs, Rust library operations and the backend. The checked
caller sequence does not settle the Journal or physical-device guarantees.
Complete P1–P8 correspondence and deployment qualification remain open.

Unpack the [replay archive](evidence/release-store-migration/store-migration-evidence.tar.xz)
and run `python3 -B store-migration-replay/reproduce.py --lean /path/to/lean`
with Lean 4.36.0-rc2. The [evidence index](evidence/release-store-migration/store-migration-evidence.json)
binds both captures, source positions and native test receipts.
