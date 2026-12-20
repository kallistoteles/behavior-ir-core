# Reference delta construction on the frozen Core candidate

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4`
and tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. The external probe links
the optimized release libraries and runs the public Store and Journal
interfaces.

The compiler checks connect three parts of the live writer. Projection
requires a declared reference marker, a direct or optional identity type,
and a stored string. For an action, the writer compares the parent and
resulting field values, emits the difference, adds edges for creations and
drops edges for removals. It sorts that list and requires the integrity
check to succeed before publication. For a migration, the old projection
uses the source schema and the new projection uses the target schema. The
checks follow the sorted changes into the stored record and through the
legacy migration publication route. The separate prepared migration
evidence covers its publication path.
[Historical index checks](release-reference-index.md) · [Prepared migration publication](release-store-migration.md)

| Language profile | Accepted events | Schema changes | Refusals | Historical comparisons |
| --- | ---: | ---: | ---: | ---: |
| 0.7 | 11 | 1 | 2 | 420 |
| 0.8 | 11 | 1 | 2 | 420 |

The corpus sets and clears optional references, retargets a populated
field, refuses an unresolved reference, and renames the optional field in
a migration. A null under the source schema stays null under the target
schema. A populated value keeps its target identity and changes the edge's
field name. The incoming reference index excludes plain optional identities. The probe compared the invocation records, bundles,
transition records and histories between Journal and InMemory. An
independent model reconstructed the edge changes and answered the historical
queries. Both fresh Journal processes preserved their files.

Eight model theorems passed a fresh Lean kernel check. They establish exact
projection, add and drop membership, reconstruction of the new relation
and the two optional-field rename cases. The controls rejected eight
changed compiler captures and four altered runtime receipts. The model
assumes exact typed declarations and row values, complete edit sets and the
index invariants recorded in the historical index checks. Composed
correspondence and production-host durability remain open.
[Correspondence requirements](contracts/correspondence.md)

## Reproduce the checks

Verify the archive against the manifest and extract it to a new directory.
The archive includes both Journal histories. Use Lean 4.36.0-rc2 with the
compiler commit in the manifest.

```sh
python3 -B native/verify_delta.py
python3 -B native/audit.py native --controls
python3 -B native/lean/reproduce.py --lean /path/to/lean
```

[Evidence manifest](evidence/release-reference-delta/reference-delta-evidence.json) · [Replay archive](evidence/release-reference-delta/reference-delta-evidence.tar.xz)
