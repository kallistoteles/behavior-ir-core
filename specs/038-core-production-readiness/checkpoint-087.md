# Checkpoint 087 — remove the unsupported iterator lookup dependency

Core is **not production ready**. The complete goal, 15 completed/37 open tasks, production Native954 and canonical quality022 remain unchanged. This is a private source-extraction candidate, with no production adoption, deployment, merge or trust/finality change.

## Result

Eight explicit first-match loops remove all `find` declarations from the complete admission extraction. Charon and the strict actual-source/body inspector succeed. Aeneas completes all 1,240 prepasses, then exits 2 on a different higher-ranked/free-lifetime signature: the `String::as_str` `FnMut` adapter. No Lean files are generated; no kernel or actual-source theorem is established. The outer worker exits 1 without a resource stop, closes its process tree/group and preserves production sources.

See the [complete result](evidence/complete-admission-087.json), [actual diagnostic](evidence/admission087-aeneas.stdout.txt), [full prepass/exception output](evidence/admission087-aeneas.stderr.txt), and [complete body inventory](evidence/admission087-body-closure.json.gz). The complete 245,399,635-byte IR is retained losslessly in the private 20,176,560-byte gzip, with both identities in the result.

## Why these source changes

The fixed086 IR inspection identifies eight direct local find calls. It also finds129 local calls passing selected slice-iterator implementations, including unrelated collectors: both inspected iterator dictionaries carry the find method slot. There are173 unresolved/nonconcrete call references; this inspection is not complete transitive reachability. [Complete inspection](evidence/iterator087-dependencies.json.gz).

The controlled candidate changes only `admit/typecheck.rs`, `semantic/module.rs` and `exact.rs`. Traversal order, first matching reference/value, clone after selection, zipped-field truncation and lazy fallback are preserved. No public signature, input, check, error order or metadata is intentionally changed. The complete new extraction has689 local Structured bodies across the same18 source files,335 types,1,240 functions,667 globals,102 traits and705 implementations. Its local inventory loses18 closure call methods and adds no local function family. These are inventory observations, not a proof of semantic equivalence.

Read the [source patch](evidence/candidate087-changes.patch), [all three complete source files](evidence/candidate087-source-complete.tar.xz), and [complete source binding](evidence/candidate087-subject.json.gz). The archive was checked member-for-member against the frozen private candidate. Source files are distributed as a complete archive to avoid duplicating large full source files in the nearly full Data filesystem. They remain raw in the private candidate. Unchanged candidate files share checked immutable inodes with086; make independent copies before mutation.

## Native and independent checks

The fresh compiled candidate matches all202 complete original admission cases (97 accepted,105 rejected), including the exact15,829,188-byte output stream and empty stderr. Two existing deterministic pretty tests and nine migration tests pass. The retained082 error mutant still differs only at `unknown_param.json`; no fresh087 semantic mutant or generic Rust equivalence theorem is claimed. [Native result](evidence/native-admission-iterator-087.json).

Independent Spec review confirms those complete stream and command records and the extraction/closure claims. Standards review establishes no hard source violation and notes one optional duplication smell in repeated parameter lookup. Neither review grants product or theorem acceptance. [Reviews](evidence/iterator087-review001.md).

Three source-frame/inverse controls pass after an actual missing-helper red. Existing typed reference/name controls remain finite helper evidence. Five publication/checkout/CAS controls pass after an actual missing-publication-module red. These do not qualify the entire orchestration. The interactive evidence-pack construction was not contemporaneously captured as a standalone source controller; no whole-orchestration qualification follows from it.

The private native compilation emits four unnecessary-parentheses warnings. Full canonical gates have not run against this private candidate; warning cleanup and all necessary source/quality checks remain required before adoption. The native driver's48MiB cache forecast underestimated its observed final growth; physical caps were respected, but the next native driver must use a larger conservative forecast (at least the parent96MiB) and fresh admission. This is not a new performance result.

## Failures and exact custody

- Inspection001 failed in diagnostic name rendering before producing its result. The display helper was repaired; inspection002 passes over the exact same immutable086 IR. The failed run remains failed.
- Allocation phase61 preparation001 stopped at a test-source range replacement after writing the correct allocation JSON. Preparation002 reuses those exact JSON bytes, retains the original clocks/boot/repair identity, and passes the actual selector red/6green controls. Only the engineering cap extends by7,200seconds to460,800; physical/per-run limits are unchanged.
- Fourteen owned closed Cargo test ELFs are retained completely as byte-checked gzip in `P/closed-canonical087-retention001`; gross164,345,528 raw bytes are replaced by56,517,606 payload bytes. [Plan](evidence/closed-canonical087-retention001-plan.json), [result](evidence/closed-canonical087-retention001-result.json). Restore originals/metadata before historical raw consumers, or admit a fresh rebuild. The canonical060 receipt qualifies closure/configuration, not individual compiler provenance.
- Successful086 rmeta and both rlib aliases are fully preserved before the new compiler build. [Custody](evidence/successful-metadata087-preservation001.json). The same cache paths now hold087 outputs: restore086 only in isolated historical reproduction, preserving the recorded hardlink group and admitting restoration space.
- Closed supervisor/context source copies remain complete in public/private tar archives: [first packet](evidence/closed-supervisor087001-plan.json.gz), [first complete transport](evidence/closed-supervisor087001-complete.tar.xz), [second packet](evidence/closed-supervisor087002-plan.json.gz), [second complete transport](evidence/closed-supervisor087002-complete.tar.xz). Restore exact raw paths/metadata before historical raw verification or rederivation. Raw index.json and receipts remain.
- Published reading-copy evacuations retain full originals privately and in Git086: [first](evidence/closed-reading-copies087-plan.json.gz), [second](evidence/closed-reading-copies087002-plan.json.gz). Restore before raw local reading/rederivation. Current086 public source checkout copies are included in the second packet; their Git blobs remain unchanged.
- Four identical immutable recorder snapshots share exact bytes with the closed boundary recorder. [Record](evidence/recorder-sharing087.json). Every pathname/raw byte/mode remains; make independent copies and restore metadata before metadata-sensitive historical use, and never edit a shared alias in place. Initial sharing preparation rejects stopped historical runs before changing any link; the corrected preparation preserves their original stopped/failure statuses and claims closure only.

All earlier custody/restoration requirements remain in force. Protected historical parameters, protected3c libraries and cleanup126 archives remain untouched.

## Next required work

Inspect the actual `String::as_str` function-adapter uses before selecting the next source change; preserve complete admission, metadata and diagnostics. Remove the candidate's source warnings and retain honest finite-test versus theorem distinctions. Close the complete actual-source P1–P8, language/action, authority/Session, observations/identities, durability/recovery/deployment, latency/lifecycle and independent release requirements. The production endpoint still misses the50/100ms target; this extraction experiment neither changes nor remeasures it.
