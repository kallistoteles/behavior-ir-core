# Stage 297 — Whole admission after the graph change

Whole-admission capture succeeds on the exact Stage 296 graph tree `0b4cd72726f72614bb351f16b4f3dc788d6d5dd0`. Strict translation exits 2 after 193.3 seconds and emits zero Lean files. The two graph diagnostics from Stage 291 disappear. The remaining 42 named diagnostics match Stage 291 exactly. The only explicit opacity remains the modeled Serde boundary. [Audit](evidence/whole-admission-after-graph297/audit.json) · [Raw receipts](evidence/whole-admission-after-graph297/archive-index.json) · [Graph source and scoped proofs](status-296-admission-graph-translation.md)

The full Rust Core suite on that same graph tree records 568 passes and two existing ignores. Whole admission and the full source correspondence remain open. The largest remaining diagnostic families are type checking and semantic hashing. [Baseline composition](status-291-combined-admission-replay.md) · [Production-readiness ledger](readiness.md)
