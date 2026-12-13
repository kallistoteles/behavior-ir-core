# Stage 590 — Stable partition of decoded action effects

The emitted Rust function partitions decoded action effects into field effects and lifecycle effects. The Lean theorem establishes the exact ordered output of both vectors for every source vector. The loop bound tracks the sum of the two output lengths and the remaining number of input effects. No action effect dispatch, iterator step, or vector push remains opaque in this theorem.

The proof is tied to the action-stage trial tree used in [Stage 587](status-587-public-module-closing.md), which separately compared 68 complete native observations. That trial's action decoder only partitions after the full effect list decodes. Correspondence for effect decoding itself, command emission payloads and composing the entire action decoder into the public admission theorem remains open.

The mounted translation uses the prior map representation, because the external map declaration must retain Lean's strictly positive occurrence in JSON values. The proof consumes no map contract. A fresh kernel accepted three roots, rejected a wrong proof for the actual partition and refused the correspondence theorem when the mathematical field-effect order was reversed. [Evidence packet](evidence/action-partition590/archive-index.json)
