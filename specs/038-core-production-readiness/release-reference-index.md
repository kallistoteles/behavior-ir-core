# Historical reference index on the frozen Core candidate

The checked source is commit `42003d56d72d38ef83177634b52a956372626cd4`
and tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`. The external probe links
the optimized release libraries and runs the existing public Store and
Journal interfaces.

The compiler checks bind an incoming reference to its target bucket, source
identity and field. An addition opens the interval at the commit position.
A removal closes the matching open interval at that position. The
historical read includes an edge from its creation position through the
position immediately before removal. The Journal passes the exact requested target and
position to its Memory index. The checked cached update inserts and
normalizes a live edge or removes that edge, then removes an empty bucket.
Eight changed compiler captures were rejected.

| Profile | Commits | Refusals | Historical index comparisons | Fresh Journal processes |
| --- | ---: | ---: | ---: | ---: |
| 0.7 | 13 | 3 | 959 | 1 |
| 0.8 | 13 | 3 | 959 | 1 |

The probe compares complete invocation records, candidate bundles, accepted
transition records and full history identities between resident Journal
and cold InMemory. An independent account model checks the exact
reference changes and each historical answer. The operation sequence
creates references, retargets the same field repeatedly, removes
unreferenced entities and refuses removal while a reference still needs
the target. The fresh Journal processes reproduced all final historical
answers and preserved all 30 Journal files. The audit refused four changed
receipts, including a retained dropped edge and a different recovered head.

Six Lean theorems passed a fresh kernel check. The model establishes the
preservation of earlier answers after additions and removals, exact boundary
membership with the interval premises, preservation of unrelated buckets,
and the two affected buckets after retargeting. The kernel refused a
substituted proof.

The interval argument assumes exact key and field equality, correct
state-to-reference deltas, and at most one open occurrence per exact edge.
The corpus covers the accounts fixture adapted to both profiles. Complete
state-to-reference correspondence, the full cache and Journal
representation relation, and physical interruption qualification remain
open. [P3 and P5 requirements](contracts/correspondence.md)

## Reproduce the checks

Verify the archive against the manifest and extract it to a new directory.
The archive includes both Journal histories and the native and formal
inputs. Use Lean 4.36.0-rc2 with the compiler commit in the manifest.

```sh
python3 -B native/verify_index.py
python3 -B native/audit.py native --controls
python3 -B native/lean/reproduce.py --lean /path/to/lean
```

The packet retains the initial harness receipts. The probe needed the public
reference edge encoding, a zero-balance removal fixture, and explicit
IR 0.8 declarations for the unchanged runtime. [Evidence manifest](evidence/release-reference-index/reference-index-evidence.json) · [Replay archive](evidence/release-reference-index/reference-index-evidence.tar.xz)
