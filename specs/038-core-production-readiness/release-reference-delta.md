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

## Reference integrity before the corrected action commit

For an exact valid parent and exact added and dropped edges, the Store
checks two conditions. A target marked for removal has no incoming edge
after the updates. An added edge points to a new entity or one still live
from the parent. Together the checks establish that all child edges point
to live entities. The converse holds when removed and newly created keys
are disjoint. With additions and replacements only, the same result
establishes positive reference presence in the local child overlay.

The captured corrected Store code reads incoming edges at the parent
position, applies only the updates for the relevant target and rejects a
nonempty surviving bucket. The added-edge loop treats a removal at the
parent position as already effective. It rejects absent targets and
propagates backend errors. The compiled action route requires successful
integrity validation before constructing incremental evidence or calling
the backend publication. It carries the prospective child only after
the backend reports an applied commit.

Seven model statements passed fresh Lean 4.30 kernel replay. Two
separately written expected types checked the integrity and local-overlay
relations. The compiler checker binds nine bodies and rejects nine
changed captures, including a jump from failed integrity validation into
the publication route. Twelve corrected integration tests passed.

The independent reference corpus ran against the corrected release
libraries under profiles 0.7 and 0.8. The 22 accepted transitions,
including two schema migrations, and four refusals matched their
published result and restart files byte for byte. The reopened Journal
and in-memory comparisons cover 840 historical index answers, with four
altered evidence controls rejected.

The closure relies on exact parent and child reference projection, the
backend's parent-position relation and the map and set primitives. It
extends the action integrity and local-validation correspondence. The
full source representation and prepared global-count relation remain open.

[Reproduction archive](evidence/release-reference-integrity/reference-integrity.tar.gz) · [Artifact manifest](evidence/release-reference-integrity/reference-integrity.json)
