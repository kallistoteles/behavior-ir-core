# Mixed recursive declaration groups: admission081

Research date: 2026-12-04. Scope: full private admission graph, existing analysis pair, no added opacity/exclusion, check skips, edited IR, or new toolchain. No compiler/build/extraction/test/Native job was run. Raw IR and its preserved gzip were neither read nor decompressed.

## Decision

**No established existing option eliminates all seven observed mixed groups.** Default-method duplication and mutable specialization are narrow transformations. Full monomorphization encounters incompatible Charon/Aeneas gates. Direct loops/matches can remove recursive closure interfaces; free clone workers can target recursive Clone proofs. Generic recursive Serialize remains unresolved. Five independent loop-control errors also prevent complete translation.

Official Aeneas [#1264](https://github.com/AeneasVerif/aeneas/issues/1264) remains open and demonstrates the same recursive FnOnce closure shape. Both [pinned FunsAnalysis 272–309][afuns] and [inspected current upstream 7d2dc399][current] reject `MixedGroup`. An unmerged fork mentioned in comments is outside scope and is not evidence of supported upstream functionality.

## Observed complete graph

Supplied identities: Charon `454586e9b770231e66d2062993e632dfc06463e2`; Aeneas `1dc8ad31b1b062a77c50e29144a6c7bba955fa09`; analysis rustc 1.100 nightly `923c95cdf`. Existing tools under `/var/tmp/behavior-ir-core036-v2/w001` remain read-only.

Primary local evidence: [result.json][result], [body-closure.json][closure], [stdout][stdout], [stderr][stderr]. Genuine Aeneas preset, promoted MIR, full `crate::admit::admit_wire` root; Charon/inspector succeed and Aeneas exits 2. Registered JSON: 243,589,717 bytes; 1,250 functions, 694 local structured bodies, 18 local source files. Aeneas reaches 1,250/1,250 prepasses, rejects the graph, and cannot translate the root signature.

Source candidate: `/var/tmp/behavior-ir-core036-v2/w039/source-candidates/admission080combined001`, seven assembly and nine expression helpers. Actual options: `monomorphize=false`, `monomorphize_mut=null`, `duplicate_defaulted_methods=false`, `remove_unused_clauses=false`, `remove_unused_self_clauses=true`, `remove_adt_clauses=true`, `no_normalize=false`, `no_reorder_decls=false`, `preset=Aeneas`; opacity/exclusion lists empty. These agree with [preset 566–582][options]. Acquisition is not Native equivalence/proof/release: compiler/cfg and Native correspondence remain unestablished and proof status unchecked.

| Group | Printed participating definitions | Source inference |
|---|---|---|
| 1 | `pretty::{wrap_if,query_text,text_in}` and text_in closure FnMut/FnOnce impls/methods | Recursive map closures at `pretty.rs:153,158`. |
| 2 | `admit::graph::references` and closure FnMut/FnOnce impls/methods | Recursive for_each at `graph.rs:17`. |
| 3 | Serialize impls/methods for `wire::{WExprKind,WExpr}` | Explicit derived methods recurse through child/container serialization. |
| 4 | `WExprKind::clone`, Clone impl/method for WExpr | Recursive owned children/containers retain Clone proofs. |
| 5 | `rename_candidate::walk` and closure FnMut/FnOnce impls/methods | Recursive mutable for_each at `typecheck.rs:75`. |
| 6 | ExprKind/QueryKind clone methods; QueryNode/Expr Clone impls/methods | Mutually recursive owned expression/query cloning. |
| 7 | derived_signature/collect_candidate_dependencies/signature_inner and closure FnOnce impl/method | Option::map calls signature_inner at `typecheck.rs:127–130`. |

Membership is observed in stdout; the right column is an inference from bounded candidate source, not a reconstruction of every IR edge. These groups mix functions and trait implementations. Recursive Rust types alone are not the rejection criterion.

## Existing transformations

### Known-impl direct calls: already active

Merged [Charon PR #210](https://github.com/AeneasVerif/charon/pull/210) replaces a trait-bundle lookup with a direct function reference when the impl is known. Its description retains generic trait-clause indirection and explicitly excludes the general solution. Pinned [skip_trait_refs_when_known.rs][known] implements it, including default calls with a known first proof; mismatched method generics can prevent rewriting. It runs before associated-type lifting ([passes 149–152][passes]). No missing flag activates it.

Prediction: direct source calls can remove a recursive generic-interface back edge. Historical PR #210 cannot newly help this pin. Aeneas rejects mixed groups in [Interp 52–107][interp], [function analysis][afuns], and [Translate 1266–1268][translate]; removing split output files cannot cure earlier failures.

### `--duplicate-defaulted-methods`: valid, narrow, low relevance

[CLI 187–192][options] concerns inherited default bodies. The [pass][duplicate] returns unless the method source is `FunSource::TraitDefault`. It flattens impl/method binders, substitutes parameters into a cloned function, marks it `TraitImpl { reuses_default: true }`, replaces the impl method reference, and preserves opacity. It runs before known-impl direct-call rewriting ([passes][passes]).

Prediction: an inherited default body's Self-mediated calls may become concrete and simpler. The pass does **not directly rewrite** derived clone/serialize methods or compiler closure call_once/call_mut implementations. Other reachable inherited methods could change; only complete extraction settles that result. It cannot be claimed to eliminate the observed groups, especially recursive container proofs in groups 3/4/6.

[Commit 48f8a5b3](https://github.com/AeneasVerif/charon/commit/48f8a5b33ba8711f3c6a6b309d743ba39ee3947d) deliberately removed this default from the Aeneas preset on 2026-07-11. Its diff gives no rationale or compatibility guarantee.

### `--monomorphize-mut`: partial mutability specialization

[CLI 88–101, 471–476][options]: bare flag means `all`; `=all` specializes type declarations too; `=except-types` leaves types unspecialized while specializing other item kinds. The [pass][partial] fixes mutable-reference structure in generic instantiations and retains other parameters. Shape substitution reconstructs original arguments (40–60); affected items receive substituted generics/fresh identities (355–456). Specialization only occurs when a type argument contains a mutable reference or infected type. Function pointers/items alone are uninfected; an uncaptured closure does not qualify merely because its signature uses mutable references (308–341). Containing types can propagate specialization and produce several versions (10–12). It runs before final SCC ordering ([passes 259–270][passes]).

Limitations:

- dyn Trait is explicitly unsupported (partial pass 335–340).
- except-types requires ADT-clause removal, which requires associated-type lifting ([options 672–684][options]); the preset enables both prerequisites.
- Pinned [tests][muttest] comment out mutable Option::map examples for missing normalization and a trait-method-generics example. These document incomplete cases, not proof this graph hits them.
- [PR #1180](https://github.com/AeneasVerif/charon/pull/1180) repaired NameMatcher support and briefly enabled the default. [Commit 102be628](https://github.com/AeneasVerif/charon/commit/102be628f20f25c576f14085d6e50b66fcf95602) disabled that default on 2026-05-29. Neither establishes current full-graph compatibility.

Prediction: mutable captures/iterators and infected generic calls may change; except-types preserves more type vocabulary. Neither systematically specializes immutable owned Expr/WExpr Clone recursion or generic Serialize recursion, so neither is a credible all-seven fix. A mutable-reference parameter alone does not imply an infected generic instantiation.

Historical constraint supplied with this task: 073 no-duplication-plus-mutable-specialization panicked in trait-Self substitution; ordinary extraction of the original source exhausted memory before later passes. These were not reproduced and **do not prove this split-source candidate fails**. Ordinary extraction success also does not establish specialization fits its budgets.

### Full `--monomorphize`: incompatible gates for this pair

Conceptually, monomorphizing nongeneric admit_wire specializes Rust type/trait arguments, not runtime WModule values, so arbitrary inputs need not be restricted. Pinned [translation code][monofront] starts monomorphic extraction from nongeneric items (397–408), and converts referenced items accordingly (121–136). Concrete Serializer instantiations and resolved trait calls could remove trait-proof edges in a compatible consumer. This mechanism is plausible; admission success is untested.

It is **not an accepted existing invocation for this pinned pair**:

1. Aeneas preset unconditionally sets no_gen_tuple_structs, ops_to_function_calls, index_to_function_calls ([options 566–582][options]).
2. Charon rejects full mono with the tuple setting and separately with either calls setting ([options 686–695][options]); preset application precedes validation. These are one-way true flags without corresponding reset CLI fields.
3. Pinned [Aeneas Main 597–602][main] requires serialized `preset=Some Aeneas`. Manually choosing compatible non-Aeneas options fails this check. Editing IR options or changing tools is outside scope.

Full-mono CLI also documents no current dyn Trait support (options 82–86); [translation 109–116][monofront] panics on nonmonomorphic item parameters. Neither proves this graph hits those cases. No claim follows about 8 GiB extraction, 256 MiB IR, builtin/name matching, loop support, or complete translation after tool changes. The gates rule out full mono as the next allowed trial.

### Other flags

Self/ADT-clause removal and normalization already ran. `--remove-unused-clauses` is not a clean general fix: [options 213–225][options] warn it may be incorrect where clauses justify copying via unsafe code. `--no-reorder-decls` omits ordering, while Aeneas uses Option.get on declarations ([FunsAnalysis][afuns], [Interp][interp]). Disabling normalization, checking, errors, or body inclusion evades qualification.

## Source shapes to investigate

These are predictions requiring a complete-root check; no edits or successful translations are claimed.

1. **Closures (1/2/5/7):** replace recursive for_each with ordered direct loops, recursive pretty-print map/collect with iteration/pushes, and derived-signature Option::map with match/direct invocation. Preserve separators, order, cache/visiting updates, shadowing, and error behavior. Avoid creating another recursive closure. This removes the specific source closure back edges while retaining bodies.
2. **Clone (4/6):** mutually recursive free workers construct every node and call one another directly; thin Clone wrappers delegate. Expand recursive Vec/Box traversal into direct worker calls rather than container clone operations requiring recursive node proofs. Nonrecursive fields can retain cloning. Wrappers alone fail if workers still clone recursive children/containers through traits. Preserve all fields, locations, hashes, ordering, and clone behavior; inspect final SCCs.
3. **Serialize (3):** unresolved separately. Moving derived bodies into helpers or serializable child wrappers can retain cycles because compound serializers accept children via T:Serialize. Consolidation/representation changes need a demonstrated acceptable graph and preserved serializer contract. Building serde_json::Value can preserve selected JSON outputs yet change generic Serializer events, enum/struct representation, and error behavior; it is not automatically equivalent to public generic Serialize implementations. No safe complete transformation is established here.

The [reorder pass][reorder] computes final dependency SCCs, so file splitting alone cannot break them. It already ignores some own-parent-impl references and Copy proofs (292–307, 395–400); additional handwritten dependency deletion is outside scope. Aeneas supports homogeneous recursive function groups ([Translate 1155–1166][translate]), motivating direct workers.

## Five independent prepass failures

[Stdout][stdout] reports these before mixed-group errors and then ignores each body. Four reject early returns inside loops; path_back_to rejects returns inside nested loops.

| Function | Exact reported span |
|---|---|
| wire::checked_wire_lengths | `crates/behavior-core/src/wire.rs`, 1325:0–1351:1 |
| admit::hash::command_declaration | `crates/behavior-core/src/admit/hash.rs`, 525:0–536:1 |
| admit::graph::path_back_to | `crates/behavior-core/src/admit/graph.rs`, 113:0–138:1 (nested) |
| admit::typecheck::Ctx::admission_expr_derived | `crates/behavior-core/src/admit/typecheck.rs`, 472:4–538:5 |
| admit::typecheck::Ctx::enum_map | `crates/behavior-core/src/admit/typecheck.rs`, 862:4–958:5 |

Pinned [PrePasses 571–581, 644–653][prepasses] contains these restrictions. Move result/error decisions after loops while preserving first failure, diagnostics, and termination; nested cases need explicit propagation. A trial leaving these bodies ignored cannot qualify full admission even if all mixed groups disappear.

## Next decision

Prefer closure/clone source reshaping over indiscriminate option combinations. Keep preset, checks, full admission root, actual local body closure. Any separately authorized option experiment should change one transformation and inspect actual options, full graph, mixed groups, root outcome. A small fixture cannot substitute for full admission. Serialize and loop failures prevent a justified completion promise; no tool fork was selected.

[options]: https://github.com/AeneasVerif/charon/blob/454586e9b770231e66d2062993e632dfc06463e2/charon/src/options.rs
[duplicate]: https://github.com/AeneasVerif/charon/blob/454586e9b770231e66d2062993e632dfc06463e2/charon/src/transform/simplify_output/duplicate_defaulted_methods.rs
[partial]: https://github.com/AeneasVerif/charon/blob/454586e9b770231e66d2062993e632dfc06463e2/charon/src/transform/normalize/partial_monomorphization.rs
[muttest]: https://github.com/AeneasVerif/charon/blob/454586e9b770231e66d2062993e632dfc06463e2/charon/tests/ui/monomorphize-mut.rs
[known]: https://github.com/AeneasVerif/charon/blob/454586e9b770231e66d2062993e632dfc06463e2/charon/src/transform/normalize/skip_trait_refs_when_known.rs
[passes]: https://github.com/AeneasVerif/charon/blob/454586e9b770231e66d2062993e632dfc06463e2/charon/src/transform/mod.rs
[reorder]: https://github.com/AeneasVerif/charon/blob/454586e9b770231e66d2062993e632dfc06463e2/charon/src/transform/add_missing_info/reorder_decls.rs
[monofront]: https://github.com/AeneasVerif/charon/blob/454586e9b770231e66d2062993e632dfc06463e2/charon/src/bin/charon-driver/translate/translate_crate.rs
[afuns]: https://github.com/AeneasVerif/aeneas/blob/1dc8ad31b1b062a77c50e29144a6c7bba955fa09/src/llbc/FunsAnalysis.ml
[interp]: https://github.com/AeneasVerif/aeneas/blob/1dc8ad31b1b062a77c50e29144a6c7bba955fa09/src/interp/Interp.ml
[translate]: https://github.com/AeneasVerif/aeneas/blob/1dc8ad31b1b062a77c50e29144a6c7bba955fa09/src/Translate.ml
[prepasses]: https://github.com/AeneasVerif/aeneas/blob/1dc8ad31b1b062a77c50e29144a6c7bba955fa09/src/PrePasses.ml
[main]: https://github.com/AeneasVerif/aeneas/blob/1dc8ad31b1b062a77c50e29144a6c7bba955fa09/src/Main.ml
[current]: https://github.com/AeneasVerif/aeneas/blob/7d2dc3990a5947c7769da8ef5e16c028fc49b592/src/llbc/FunsAnalysis.ml
[result]: /var/tmp/behavior-ir-core036-v2/w039/typing-extractions/admission081combined001/result.json
[closure]: /var/tmp/behavior-ir-core036-v2/w039/typing-extractions/admission081combined001/body-closure.json
[stdout]: /var/tmp/behavior-ir-core036-v2/w039/typing-extractions/admission081combined001/aeneas.stdout.txt
[stderr]: /var/tmp/behavior-ir-core036-v2/w039/typing-extractions/admission081combined001/aeneas.stderr.txt
