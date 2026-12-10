# Stage 172 — Transitive locality and skipped dependencies

The exact native locality gates rejected rules with transitive nonlocal dependencies even when the ordinary evaluator skipped those dependencies. A separate Lean model proves that an admitted local tree has no outside reads and preserves its complete model result and ordered provider-read trace under arbitrary changes to the outside provider.

## Native results

The driver compiles the original Store dependency classifier and links the release Core's existing prepared-support classifier and ordinary evaluator. It checks Wire 0.7 and 0.8 with alias chains of zero, one, three and seven layers. The controls put entity-existence and incoming-reference dependencies under ordinary scalar expressions, short-circuited conjunction and disjunction, and the fallback of an optional expression. The exact native evaluator and classifier also use the same target-first, name-fallback resolution for admitted CommandIntents derived references. [Build and source bindings](evidence/locality172/build.json.gz) · [Frozen fixture matrix](evidence/locality172/fixtures.json.gz)

| Measured outcome | Cases |
| --- | ---: |
| Modules checked | 134 |
| Ordinary admission refusals for entity-scoped Count or Fold | 4 |
| Admitted by the local overlay gate | 42 |
| Admitted by the prepared-support gate | 46 |
| Ordinary evaluations with expected diagnostic and fact trace | 724 |
| Evaluations with a suppressed nonlocal read | 240 |
| Evaluations preserving the injected provider error | 80 |

The synthesized-reference cases stay eligible for local validation and read only target existence. The native prepared-support gate additionally accepts the tested literal global and bounded Select count for each profile. The wider global and mixed-root cases select the full path. The exact evaluation diagnostics show the difference between a rule violation, a suppressed read, and a propagated provider failure. [Native outcomes](evidence/locality172/native-cases.json.gz) · [Independent recheck](evidence/locality172/audit.json)

The first compiled control stops scanning a scalar expression after its first operand. It incorrectly accepts a hidden existence dependency on the right of a conjunction. The second ignores a derived body's classification, which incorrectly accepts a nonlocal aliased rule. The harness detects both on the frozen matrix. The initial fixture attempt used the wrong Wire field for an entity ID type. The corrected fixtures use the native decoder's expected field and preserve the original compiled drivers. [Process and build receipts](evidence/locality172/result.json.gz) · [Reproduction archive](evidence/locality172/reproduction.tar.gz)

## Mathematical scope

Four Lean roots establish provider independence, an empty outside-read trace for eligible trees, rejection of a suppressed nonlocal branch, and closure through a resolved alias. The model uses explicit premises for scalar primitive behavior, local binding and resolution. A separate expected-type import passed, as did rejection of two false acceptance claims. The native tests cover the corresponding gates and actual evaluations in the frozen cases. Full source refinement of every scalar, binder and derived-expression path, the global and reference obligations, and physical release qualification remain open. [Lean contract](evidence/locality172/Locality.lean) · [Proof receipt](evidence/locality172/proof.json) · [P3 and deployment requirements](contracts/correspondence.md)
