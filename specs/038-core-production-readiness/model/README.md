# Independent semantic foundations

These Lean modules define bounded arithmetic and logical evaluation sequencing independently of Rust. They are part of T007, not a complete Core model or a proof of the running implementation.

`Core038.Numeric` defines checked signed64 integers, reduced rational bounds of511 bits, decimal/fixed representability, six rounding modes, typed rescale and intermediate-checked integer sums. `Core038.Sequencing` defines error/event sequencing, lazy Boolean operators, option defaults and guarded payloads. The events describe logical work; they are not Core's complete serialized observations.

The frozen30 expected roots include17 universally quantified laws and13 closed discriminating regressions. A fresh independent kernel checked their2224 transitive declarations. The only permitted axioms were Classical.choice, Quot.sound and propext. A second fresh check accepted a harmless source comment. Seven controlled defects were rejected: enlarged integer/exact domains, incorrect negative half-up rounding, deferred overflow, eager Boolean evaluation, a weakened theorem and an injected axiom. The checker also rejected an actual invalid proof term.

The definitive supervised run is `evidence/semantic-model-final001/receipt.json`; source/tool identities, all earlier attempts and compressed lossless proof exports are linked by [semantic-model-001.json](../evidence/semantic-model-001.json). Reproduction uses the existing owned runner and `inputs/model_gate.py`; the recorded tool manifest pins the SDK and43 checker dependencies. Compilation alone is not this proof check.

Remaining model work includes typed syntax/values, references, queries, rules, lifecycle, reads, migrations, admission/normalization, exact numeric text grammar and complete structured diagnostics. Native integer/BigInt/rational/JSON/container representation relations, actual observation encoding and all P1–P8 source correspondences remain open. No runtime source changed in this increment. T007 remains unchecked.
