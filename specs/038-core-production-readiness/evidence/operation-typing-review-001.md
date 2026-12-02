# Independent review — typing044

Two fresh-context reviewers inspected the fixed6ba47a84→4330703c diff and the subsequent corrected sources/evidence. The scoped spec sources were038 spec/plan/tasks/correspondence, the declared typing plan and004 numeric contract. Native source and the whole production objective were retained. No reviewer executed a new proof or inferred native correspondence from model checks.

## Standards

Two P2 findings at4330703c were corrected before publication:

- The controller forced every mutant to exit1 after successful checks. The retained survivor red/green elaborates all13 modules in both cases; the old controller raises an assertion, while the corrected controller returns0. Unexpected surviving mutations now fail the retention expectation rather than masquerading as rejection.
- Cleanup129/130 omitted an explicit current-user ownership predicate. Both add `st_uid == os.getuid()`. All18 rows across the nine plans existing at correction review recorded current uid1000; no ownership breach was found. Complete executed old and corrected controllers remain retained.

The original permission-control attempt is lint-only and excluded. Corrected002 reaches OT012's false proposition. All ten effective semantic controls have actual named Lean proof failures and no forced final assertion. The exact controller source frame, survivor artifacts and historical ownership rows were independently checked.

Final evidence review found no unresolved hard Standards finding. One P3 heuristic remains: cleanup129/130 duplicate substantial frozen-controller logic. This is possible Duplicated Code, not a hard violation or established runtime-complexity problem. Historical executed versions stay intact; future maintenance can share the qualification mechanism without rewriting their identities.

## Spec

No actionable source/spec discrepancy was found. Complete operator dispatch was compared with native `semantic/types.rs` and normalized typing with `admit/typecheck.rs` and004 numeric typing. Exact precedence, conversions, nominal identity/permissions, arity failures, folds, enum mapping and locality agree at the reviewed definition level. This review is not a Rust equivalence proof.

The conversion-preimage judgment deliberately abstracts conversion syntax/folding. Its positive witnesses are mathematical examples rather than admitted native programs. T007, native admission/evaluation safety, Rust equivalence, complete transitions/errors/observations and P1–P8 remain open. No scope creep or unsupported production-completion claim was found.

## Independent evidence verification

Both reviewers verified the1,622,500-byte archive and all815 payloads/2,294 mappings, including mapped current source bytes/modes. They checked all58 precursor closure identities,32 model subjects and successful retention003 closure. Baseline009 and benign002 each match102 expected roots and allowed-axiom audits, fresh-kernel acceptance and deliberately invalid-proof rejection. The102-root checks cover4,012 selected transitive declarations; the earlier98-root006 check covers4,004 and remains separate.

Ten effective semantic controls, two audit controls and survivor red/green have the stated diagnostics. Quota failures, the excluded linter control and SpawnError retention002 retain their original failed outcomes. The failed retention001 partial compressed copy matches its relocation ledger's bytes/hash/mode/owner.

Cleanup135's20 removed raw paths map to12 verified payloads in the unchanged published016–018 archives, with ten successful closure records and exact restoration mappings. All1,627 native source inputs remain unchanged. The six phase23 controls fail against the old selector and pass against the corrected selector, preserving the original clocks and other bounds.

Standards:0 unresolved hard findings,1 nonblocking heuristic;2 earlier P2 findings resolved. Spec:0 actionable findings. Whole-product release reproduction and production readiness remain unestablished.
