# Stage 227 — A smaller admission translation boundary

The five-file admission variant uses explicit first-error breaks and direct ordered iteration. On the exact Core runtime source at `92376ff45bd1af663613ea731f96867998e3df04`, the same strict translator reports **5 to 0 loop-return diagnostics** and **7 to 3 mixed recursive groups**. The formatted variant at Git tree `bf8993153ccd8e42541f4ae830b3c7867f84d85c` was built and checked independently of the first prototype. [Reviewable patch](evidence/admission-control-flow227/control-flow227.patch) · [Results](evidence/admission-control-flow227/audit.json) · [Recorded inputs and commands](evidence/admission-control-flow227/archive-index.json)

| Check | Result on the formatted variant |
| --- | --- |
| Strict complete `admit_wire` acquisition | 672 structured local bodies, 18 source files matched to the staged input |
| Strict Lean translation | Exit 2, 0 generated files |
| Archived admission corpus | 202 complete results match the exact runtime on both public entrypoints, including 97 admissions and 105 refusals |
| Three-vertex dependency graphs | All 512 complete original results match, including 25 independently checked evaluation orders and 487 cases with valid cycle witnesses |
| Focused unchanged Rust suites | 60 passes across admission, migration, formatting round trips, serialization, reads, and command identity and admission |
| Lean control-flow laws | Five checked roots, four separately typed expectations and a rejected wrong visited-prefix control |

The remaining mixed groups are recursive Serde serialization for wire expressions and recursive `Clone` implementations for wire and typed expressions. The actual translator still stops before emitting a Lean program. The positive evidence binds the native outputs to the staged source, with the exact compiler graph and byte identities recorded. It includes a losslessly preserved local copy of the complete compiler graph.

The Lean laws check that recording the first result and breaking preserves the ordered sequence of visited inputs and the returned result. The ordered collection and visit laws capture the corresponding loop equations for the direct traversal changes. The model uses an explicit iteration step and relies on the relation between the native iteration and that mathematical step. Whole admission, the remaining native library and compiler refinements, and the composed P1 relation remain open.

The first native test invocation lacked the pinned Python executable on its path. All eight suites passed after the environment correction. A formatting check on the initial prototype also identified one line-wrap difference. The final package uses the formatted source and retains the original receipts. [Release candidate assessment](status-225-current-candidate-acceptance.md) · [Stage 226 baseline](status-226-current-admission-acquisition.md)
