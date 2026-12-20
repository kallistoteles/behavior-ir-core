# Verified snapshot reuse on the frozen Core candidate

The compiled checks bind snapshot reuse and promotion to source
`42003d56d72d38ef83177634b52a956372626cd4` and tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010`.

| Path | Checked property |
| --- | --- |
| Snapshot lookup | The Store computes an identity with the full captured history, schema, admitted program wire bytes and validation profile. For a nonzero position it first reads the record and checks its position and result state. A matching identity reuses that slot's facts. A cache miss invokes full snapshot validation and installs the successful facts with an empty checked-work field. |
| Prepared work | Lookup and retention both match the facts owner. A prospective child also checks the exact parent and successor position. The prepared routes require matching checked record content. The local candidate route checks the candidate snapshot before preparing a carry. |
| Publication and carry | The commit applies a pending update only on the backend's applied outcome. It forwards the same proposed head, versions, removals and references that it sent to publication. The carry matches the accepted child and cached parent and requires unique ownership of the facts. A prepared update must acquire its own unique view and apply successfully. The carry clears the old checked work, updates the facts and references, and installs the child identity last. |

The selected functions cover 1,282 reachable normal blocks. Seven altered
routes were rejected, including a history-identity bypass, a different facts
owner, a failed prepared update, and promotion after a failed compare-and-swap.
In the default configuration, 61 native test executions passed. Another 15
passed with the validation counters enabled. Five existing tests retain their
ignored status. The archive retains an initial test selection that matched zero
Core tests and the corrected run.

Four independent Lean statements passed fresh kernel replay. They check exact
identity on reuse, preservation of the old slot without an applied commit,
the requirements for installing the exact new child, and preservation of
values outside the modeled edit set. Eight examples include changed history
and profile, shared facts and a failed prepared update.

The compiled checks bind the selected cache and publication effects. The
model treats identity comparison, accepted publication, unique ownership
and the committed edit list as separately justified inputs. Complete
dependency extraction, prepared view semantics, backend durability, and their
composition into P3 remain open. [Whole-Core correspondence](contracts/correspondence.md)

Extract the [evidence archive](evidence/release-snapshot-reuse/snapshot-reuse-evidence.tar.xz)
and run `python3 -B native/verify_snapshot.py`. The [evidence index](evidence/release-snapshot-reuse/snapshot-reuse-evidence.json)
records the source, compiler, test receipts, and Lean inputs.
