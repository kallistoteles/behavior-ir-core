# Status 147 — derive the governance candidate digest once

2026-12-09 · The staged Verify and Store change removes one canonical hash from successful governance candidate construction when strict decoding preserves the complete value. The resident trace had measured 12–15 ms for construction and validation together. The native build stopped at storage admission before invoking Rust. The patch passes the pinned formatter and applies to the two exact staged inputs. [Trace](status-146-commit-attribution.md) · [Patch](inputs/endpoint147/candidate.patch) · [Source hashes](evidence/endpoint147/source.json)

## Exactness of the proposed reuse

The existing Store producer hashes its complete candidate content, places the digest and content inside a closed envelope, and passes the envelope to Verify. Verify validates the complete decoded candidate and hashes the content again before accepting the claim.

The candidate changes where the first hash is computed. Verify derives it from the caller's content and builds the same envelope. Strict decoding and all content validators still run. The digest can replace the second computation only if the decoded content compares equal to the exact input. If strict decoding changes the value, the original second hash and digest comparison run. This depends on the pinned canonical JSON representation producing equal bytes from equal accepted values, and on the original Store conversion of a JSON value preserving that representation. The ordinary public text and value decoders still recompute the identity from decoded content. Store keeps its original error strings through transparent error variants. The new path confers neither live state validity nor publication authority. [Implementation](inputs/endpoint147/candidate.patch)

The fixture checker independently derived the recorded digest for finish, activate and migration. These checks cover documented inputs of 118,513, 118,923 and 1,655 canonical bytes respectively. They confirm fixture identity and the default for an omitted empty lifecycle array. The prepared Rust comparison exercises those original results, invalid and deep content, and wrong digests on both ordinary decoders. It also alternates the order of the previous and proposed construction on the two action fixtures. Native equivalence, timing and restart comparisons remain to be run. [Fixture bindings](evidence/endpoint147/fixtures.json) · [Fixture check](evidence/endpoint147/fixture-check.json) · [Rust comparison](inputs/endpoint147/compare.rs) · [Endpoint runner](inputs/endpoint147/minimal.py)

## Build status

The first admission refused the projected data-space use. The retry reserved zero new data bytes because the build can write only to its owned tmpfs directory. By then the root free-space check also failed. The host volume had about 4.51 GB free at the start of this work, 3.16 GB when checked after the second refusal, and under 1 GB during later checks. No Core compilation started and no files were reclaimed. The existing diagnostic limits and canonical qualification limits still apply. [Admission record](evidence/endpoint147/admission-attempt.json) · [Build controller](inputs/endpoint147/build.py)

The readiness ledger remains at **15 complete and 37 open**.
