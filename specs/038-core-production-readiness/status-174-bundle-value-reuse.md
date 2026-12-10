# Stage 174 — Reuse of the action bundle’s encoded value

Reusing the encoded action bundle reduced the isolated native finalizer’s median by about 1.3–1.5 ms. The two complete-operation pairs gave opposite median results, and the candidate p95 was higher in both. The selected file-backed release is Stage 160. [Independent audit](evidence/bundletree174/audit.json) · [Selected release](status-165-exact-source-resident-matrix.md)

## Complete operation

Both pairs used the same 256-object, eight-step prefix fixture, exact product interval and separate ordinary reference audit. Each arm ran eight warmups and 128 measured operations on private tmpfs. The second pair reused the same binaries in reverse order. [Frozen profile](evidence/bundletree174/profile.json) · [Build and raw run receipts](evidence/bundletree174/archive-index.json)

| Order | Baseline p50 / p95 | Candidate p50 / p95 |
| --- | ---: | ---: |
| Baseline first | 45.00 / 54.69 ms | 49.22 / 57.87 ms |
| Candidate first | 50.04 / 55.37 ms | 48.33 / 55.79 ms |

Each arm matched all 692 previously archived products and all 136 complete original observations. The audit independently recomputed the canonical bundle and transition identities for all 144 events in each journal, including the initial prefix, then verified the exact fresh-process reply and absence of an extra append. Fresh-process recovery took 14.12–14.84 s across the four runs. The phase medians include a 1.87 ms shift in the preparation interval in the first pair, before the modified finalizer runs. The total comparison provides no repeatable speedup for selecting this patch. [Independent audit and phase medians](evidence/bundletree174/audit.json) · [Archived release matrix](status-165-exact-source-resident-matrix.md)

## Isolated finalizer and exactness

The patch computes the bundle hash from the same serialized JSON value that it inserts into the event. The derived event serializer emits the original bundle field in its original slot while the large decision and facts fields have temporary placeholders. The original typed values are restored and the bundle slot receives the complete encoded value before the original event hashing and strict-reader check. The validation-work counters still record the same complete inputs. The measured candidate changes only `documents.rs`. [Candidate patch](evidence/bundletree174/candidate.patch)

The isolated baseline–candidate–candidate–baseline sequence measures the actual bundle hash, event hash and event encoding, with 32 warmups and 128 measured calls in each run. Its baseline medians were 9.13 and 9.31 ms, and its candidate medians were 7.88 and 7.85 ms. Six native encodings matched byte for byte, including Wire 0.8, a legacy envelope, nested hash fields, Unicode, integer limits and deeper fallback values. Eight exact error results matched, including float paths and error precedence. The separately compiled omission control lost the event hash on the archived v2 case. [Results and controls](evidence/bundletree174/archive-index.json)

Three fresh Lean roots give ordered-field replacement, encoding congruence and preservation of the order of bundle validation, event validation and rendering. The expected-type checks passed and both false replacement claims failed. The model assumes the derived serializer's original bundle field position and unchanged sibling values. The native controls check those conditions on their tested inputs. Whole-source toolchain and Serde representation refinement, full P6 composition and the physical deployment gates remain open. [Lean model](evidence/bundletree174/BundleTree.lean) · [Proof receipt](evidence/bundletree174/proof.json) · [Physical admission](evidence/resident165/admission.json)

Two controller launches stopped before a measurement because of path handling. The retained archive includes the initial launcher source and recovery receipts. The proof archive also preserves its two initial development errors and the final fresh checks. [Reproduction archive](evidence/bundletree174/archive-index.json)
