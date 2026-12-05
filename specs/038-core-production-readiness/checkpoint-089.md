# Checkpoint089 — preserve exact admission through callback compatibility work

**Core is not production ready.** The full objective remains active:15 completed/37 open tasks, with all whole-source P1–P8, complete language/action, authority/Session, observations/identities, durability/recovery/deployment, latency/lifecycle and independent release requirements retained. Production Native954 and canonical quality022 are unchanged. Neither candidate is adopted, merged or deployed.

## Results

| Private candidate | Native finite checks | Complete extraction/inspection | Aeneas result |
| --- | --- | --- | --- |
|088 |202 complete cases,2 pretty tests,9 migration tests; compiler stderr empty |693 local Structured bodies,18 source files,1242 function prepasses |Exit2 at `bounds::literal_parts` FnOnce signature; the earlier `String::as_str` error is absent |
|089 |202 complete cases,2 pretty tests,9 migration tests; compiler stderr empty |692 local Structured bodies,18 source files,1241 function prepasses |Exit2 at `str::trim_end_matches`, used at exact.rs269; the prior reported callback errors are absent |

Both candidates match the complete15,829,188-byte reference admission stream, with97 accepted/105 rejected unique cases and both text/wire APIs checked. The retained082 error mutant still differs only at `unknown_param.json`; no fresh088/089 semantic mutant is claimed. No property-test cases are claimed. Both actual native workers exit0 and both full-root workers exit1 without resource stops; every tree/group closes and production source remains unchanged.

No Lean files are generated. No kernel, generic Rust/Lean/compiler/library/heap theorem, whole-source correspondence, candidate canonical quality or production acceptance is established. These are retained translation failures with finite native conformance, not a proof of complete Core.

[Native088](evidence/native-admission-088.json), [native089](evidence/native-admission-089.json), [complete088 result](evidence/complete-admission-088.json), [complete089 result](evidence/complete-admission-089.json), [088 diagnostic](evidence/admission088-aeneas.stdout.txt), [089 diagnostic](evidence/admission089-aeneas.stdout.txt). Complete stderr/prepass streams are retained alongside them.

## Source changes and exact subjects

088 replaces the two explicit `.map(String::as_str)` function items with closures calling the same method on the same references. It also removes the four unnecessary-parentheses warnings from087. 089 replaces three selected named callbacks with same-input forwarding closures: the checked-length `decode_failure` mapping, `literal_parts` in bounds calculation, and the `Dec` constructor in `parse_str`. Other named callback sites remain unchanged. The source scan distinguishes relevant bodies from unreachable helpers; it is not an exhaustive typed callback analysis.

The closures retain Option/Result short-circuiting, exactly the same calls/inputs/results, error order, metadata and public signatures. The native comparisons support those claims in the frozen corpus; they do not prove universal source equivalence. There is no new runtime latency measurement or claimed speedup.

- [Readable source patch](evidence/candidate088089-changes.patch).
- [Complete six changed source members](evidence/candidate088089-source-complete.tar.xz), namespaced by088/089. Source bytes are complete; transport metadata is canonicalized, not a historical filesystem-metadata snapshot.
- [Complete original subject bytes](evidence/candidate088089-subjects.tar.xz), members `088/candidate-subject.json` and `089/candidate-subject.json`.
- [Complete body/source inventories](evidence/admission088089-body-closures.tar.xz), members `088/body-closure.json` and `089/body-closure.json`.

Full raw IR identities and complete private gzip locations are recorded in each result. Private088 retains245,431,899 raw bytes as20,161,053 compressed bytes; private089 retains245,440,548 raw bytes as20,163,821 compressed bytes. No IR is edited or validation skipped, and the root remains actual `crate::admit::admit_wire` with the same strict settings. The inventories' root `body_sha256` hashes canonical serialized IR-body bytes, not source text.

## Independent review and controls

Fresh Spec and Standards reviews find no introduced source defect in either candidate. Spec follow-ups independently verify both pinned subjects, complete native streams/commands, exact source identities, full extraction counts/diagnostics and clean closure. No Standards smell finding is reported. Reviews withhold theorem and product acceptance. [Review record](evidence/callback088089-review001.md).

Each source transformation has an actual missing-helper red followed by three passing exact-frame/inverse controls. The new complete-byte bundle helper has an actual missing-module red followed by three controls covering full named bytes, altered payload/domain rejection and unsafe/duplicate/oversized members. Its builder captures its own/helper/test source before setup at `P/packet089-source001`; all14 public payload identities are checked independently. Whole-orchestration qualification remains incomplete.

The publication controller now reserves the bounded pack/index, two filesystem blocks, every measured changed tree, and commit/ref allowance together. The retained087 failure occurred after installing its pack but before commit because the remaining tree/ref reservation did not fit. The actual old768KiB policy fails the new regression; seven checks pass with the corrected formula. The measured case reserves950,272 bytes prospectively. [Old retained failure](evidence/publication087-first-commit-reservation.json). Active checkout and every real index byte remain protected by the existing snapshot/CAS checks. Physical caps and admission floors are unchanged.

## Lossless storage custody

Here `P=/var/tmp/behavior-ir-core036-v2/w039`. All earlier custody/restoration requirements remain binding. Current Native954/a11f inventories, quality021/022, protected3c libraries and historical parameter payloads remain unchanged. No cleanup126 archive payload is read or retired.

- Fourteen closed owned Cargo test ELFs in each of088/089 are fully retained as verified gzip before raw retirement. [088 plan](evidence/closed-canonical088-retention001-plan.json), [089 plan](evidence/closed-canonical089-retention001-plan.json). Restore complete originals/metadata before historical raw consumers, or admit a fresh rebuild. Canonical060 is a closure/configuration reference, not individual compiler provenance.
- Six published reading copies in088, ten in089001 and six in089002 are relocated with full private bytes/metadata and exact Git087 comparison. [088](evidence/closed-reading-copies088-plan.json.gz), [089001](evidence/closed-reading-copies089-plan.json.gz), [089002](evidence/closed-reading-copies089002-plan.json.gz). These include old compressed source inventories/subjects; restore exact raw paths before historical reading, verification or rederivation. Their public Git blobs are retained, not deleted.
- Successful087 and088 compiler metadata, including both rlib aliases, is completely retained before replacement. [088 preservation](evidence/successful-metadata088-preservation001.json), [089 preservation](evidence/successful-metadata089-preservation001.json). The same cache paths now hold089 outputs. Restore old versions only in isolated historical reproduction, preserving hardlink groups and admitting restoration space.
- Closed supervisor/context `.py` copies remain complete in public/private tar archives. [088 plan](evidence/closed-supervisor088001-plan.json.gz), [088 complete bytes](evidence/closed-supervisor088001-complete.tar.xz), [089 plan](evidence/closed-supervisor089001-plan.json.gz), [089 complete bytes](evidence/closed-supervisor089001-complete.tar.xz). Restore original raw paths/metadata before historical source-capture verification. Raw index.json and receipts remain.
- Closed086/087/088 stdout copies share the exact immutable baseline082 bytes. [Sharing record](evidence/stream-sharing089.json). Every raw byte/path/mode remains; make independent copies before writes or metadata-sensitive historical use, restore recorded metadata, and never rerun into or modify shared historical outputs in place.
- The additional087 recorder-sharing record is now public: [exact metadata](evidence/recorder-sharing087003.json). Failed/stopped historical run statuses are preserved; closure-only qualification is not a pass promotion.

## Next required work

Investigate the exact formatter's `frac.trim_end_matches('0')` and related leading-zero handling. Any replacement must preserve numeric formatting, negative-zero behavior, input rejection, Unicode/byte boundaries, error order and identities, with focused checks against the unchanged formatter before adoption. Keep the complete root/semantics and mathematical obligations intact. There is still no new Core production-readiness or50/100ms acceptance result.
