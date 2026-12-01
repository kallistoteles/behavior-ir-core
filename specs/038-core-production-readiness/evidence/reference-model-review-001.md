# Reference-model checkpoint041 review

Fixed base: `033ebb31d8f1af823e25ad50f227ebed33075906`.
Reviewed head: `ea50e84495c0bcd00f6dfa30d1a47e560c2db93d`.
Diff: `git diff 033ebb31d8f1af823e25ad50f227ebed33075906...ea50e84495c0bcd00f6dfa30d1a47e560c2db93d -- specs/038-core-production-readiness`.

Two fresh read-only agents reviewed the increment under the code-review skill. Neither ran builds or changed source. Whole-Core proof, performance and release validation remain open.

## Standards

Standards review: **0 documented-standard breaches; 0 actionable heuristic findings.**

Reviewed the handwritten Lean model/checks, gate, cleanup, retention/index controllers and documentation against `.specify/memory/constitution.md`.

- Principle III: retained `reference-model-red001/stdout.txt` records the missing-module failure before implementation; subsequent proof-development failures are distinguished from successful checks.
- Principles V/VII: errors and reference state are explicit. Documentation consistently limits authority to the supplied mathematical carrier, identifies the checked roots, and separates resource/setup failures from semantic or axiom rejection.
- Principle VI: the existing plan explicitly includes pinned Lean and Python development checks; this increment introduces no new runtime dependency or verifier abstraction.
- Retention and cleanup preserve qualified evidence and distinguish historical controller versions.

The repeated checks in retention/index serve different evidence stages; I found no sufficiently strong maintainability issue to recommend refactoring them in this increment.

This assessment does **not** close T007, native correspondence or production readiness. It is read-only inspection; I ran no builds or merge gates and changed no files.

## Spec

0 Spec findings: no missing claimed requirement, unrequested scope creep, or incorrect implementation identified.

The frozen increment explicitly says “no native equivalence, complete admission, full T007 or P1–P8 completion follows from this layer.” The implementation and updated checkpoint/readiness/task documents preserve that boundary. Canonical edge ordering/deduplication, admitted-state premises, acquisition, original error construction and Rust correspondence remain explicitly open. Native `incoming_s` does sort/deduplicate; `references_of` does silently omit malformed values, consistent with the documented limitations.

Evidence supports the claimed fifteen universal roots and nineteen separate closed examples:

- Both retained positive results contain fifteen audited roots and successful fresh-kernel logs.
- Wrong-target, omitted-incoming and forgotten-history controls fail for their intended semantic reasons.
- Weak theorem and injected-axiom controls show the expected distinct audit diagnostics; both positive runs record invalid-proof rejection.
- The red archive contains all nineteen examples before the missing reference module, satisfying FR-011’s “New executable behavior follows genuine tests-first development.” Subsequent example changes only rename `exists` to `hasEntity`.
- Independently verified all archive payload hashes: 307 logical files, 113 payloads, 242,784 bytes. Early controller limitations and excluded reproducible binaries are disclosed.
- Verified all fourteen receipt/source-after hashes, closure states and matching native-source manifest identities. Quota/setup failures remain failures.

Cleanup119 qualifies three closed identical binaries before sharing, retains paths/bytes/metadata, and records the stated 239,566,848-byte reclamation, consistent with FR-013.

FR-004 says “Model-only theorems and finite examples cannot substitute for missing native relations”; none are substituted here. Full T007, P1–P8 and production/performance work remain deliberate open obligations, not defects falsely claimed complete.

Standards:0 findings; Spec:0 findings. Neither axis identifies a blocking issue in this increment.
