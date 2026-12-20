# Schema continuity at a captured Store head

Candidate `42003d56d72d38ef83177634b52a956372626cd4`, tree
`919aa091db78e3a2331f121c0ccd27f77c0e8010`.

The native compiler checks cover schema selection, the captured migration
endpoint, and each step of the backward schema walk. The schema at the
head must be within its captured history. Each introduction must use the
expected position, record identity, source and target identities, and target
declarations. The predecessor must be strictly earlier. Success requires
equality with the complete original schema at position zero.

The checker examined 125 reachable normal blocks in the inspection routine.
It also checked the compiled head and predecessor lookup bodies. Six changed
guards were rejected, including a nondecreasing predecessor and a different
complete schema at the root.

The independent Lean model proves that every successful walk gives a chain
of strictly earlier checked predecessors ending at the exact original
schema. A valid chain is recovered with a budget of the starting position
plus one. Four roots passed fresh kernel replay, and a substituted proof
was rejected. The model assumes the checked predecessor operation supplied
by the caller. The native checks bind the relevant call sequence and branch
conditions on the release candidate.

All 63 creation, Journal and migration tests passed with the pinned Z3
executable. The first run's three trusted migration failures were missing
solver errors. The evidence includes that log and the successful rerun.

[Evidence archive](evidence/release-store-schema-walk/schema-walk-evidence.tar.xz) · [Checks and checksums](evidence/release-store-schema-walk/schema-walk-evidence.json)

Extract the archive and run `python3 -B native-writer/verify_schema_walk.py`
for the native checks. Run `python3 -B native-writer/schema-lean/reproduce.py
--lean /path/to/lean` with Lean 4.36.0-rc2 for the kernel replay.

The native checks use the existing record and schema operations and assume
immutable backend history. Complete seed validation, history replay
correspondence and intended-host qualification remain open.
[Production release decision](release-candidate.md)
