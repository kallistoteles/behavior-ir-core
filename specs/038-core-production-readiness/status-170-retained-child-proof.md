# Stage 170 — Source-bound retained-child checks

Seven Lean roots check the retained-child admission rule, distinct-history lookup, and preservation of untouched rows. The verbatim Rust transfer bodies agree with the independent decision rule on all 16,384 combinations of the harness inputs. Compiled variants that omit the record or epoch check are both rejected.

## Which production boundary was checked

The extraction binds `Store::carry_incremental_child`, `PreparedSnapshot::apply`, and the ordinary Store lookup to the exact file-backed release at commit `29bc261f80842fdfe0000680573b19db0a382d52`. The Store calls the transfer after the backend returns `CasOutcome::Applied`. The source check also pins the later lookup to equality of the complete snapshot identity. [Extraction and source hashes](evidence/carry170/extraction.json) · [Native transfer](https://github.com/kallistoteles/behavior-ir-core/blob/29bc261f80842fdfe0000680573b19db0a382d52/crates/behavior-store/src/store/incremental/mod.rs#L165)

The tested decision installs a new cache entry only when all of the following hold.

- A pending child exists, no removal is present, and the published state, position, record and effective schema match that child.
- The current cache belongs to the exact pending parent and its facts are exclusively owned.
- When the child carries prepared work, that prepared parent is present and exclusively owned, and its epoch matches the child token.

A missing pending child leaves the old entry in place. The separate lookup law shows that the old entry cannot satisfy the equality check at a later history position, even with the same state contents. The abstract row-extension law preserves each untouched key, including absence. [Checked contract](evidence/carry170/Contract.lean)

## What the compiled checks establish

| Result | Finite harness cases |
| --- | ---: |
| No pending child, existing entry preserved | 8,192 |
| Pending child discarded | 8,174 |
| Child installed | 18 |

The harness compiles the original Rust method bodies with standard Rust `Arc`, `Mutex`, and maps. Its stand-in data structures make the individual guard inputs controllable. It checks both explicit and genesis-default schemas, changes in the history record with the same state, missing and shared cache entries, and wrong epochs. On each successful finite transfer it checks the exact new identity and cleared checked result, retained unaffected rows, changed values and templates, duplicate incoming-edge insertion, and removal of the final edge. Shared fact aliases preserve their original data, and shared prepared aliases keep their original epoch.

Removing the native record-ID comparison accepts an invalid child in case 943. Removing the native epoch guard accepts an invalid child in case 8127. Two false Lean claims for the same boundaries are also rejected. The independent audit recomputes the 16,384-case counts and checks the first counterexamples and exact source bindings. [Native execution and Lean receipts](evidence/carry170/result.json) · [Independent recheck](evidence/carry170/audit.json) · [Reproduction archive](evidence/carry170/reproduction.tar.gz)

## Remaining obligations

The Lean translation covers the transfer decision under explicit field-equality and ownership premises. The native harness exercises the exact bodies with controlled stand-in data. Together these establish a source-bound part of P3. Full native dependency completeness, conversion of all actual representations, backend acceptance and durability, and composition with exact observation semantics remain required. The initial local Lean launch could not create a thread under its 2 GiB address-space cap. The successful isolated run used the established 3 GiB cap. [Full P1–P8 contract](contracts/correspondence.md) · [Physical qualification status](evidence/resident165/admission.json)
