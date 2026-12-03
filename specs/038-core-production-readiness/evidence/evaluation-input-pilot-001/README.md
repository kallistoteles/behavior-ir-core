# Evaluation input evidence

[inputs.tar.xz](inputs.tar.xz) retains965 complete members in1,687,116bytes, SHA256 `da8d6acf1b563ad5266f16d04e0df2d1d2f2ac390f28b00f90fcc09e168a6abf`. [manifest.json.gz](manifest.json.gz) is complete standard gzip JSON. Every member is roundtrip checked; omission and corruption reject. Preserved exports are losslessly rehydrated to complete raw tar paths. Sources, full produced exports, invalid proofs, checker Lean/C, commands, controls and failed attempts remain; reproducible compiled caches are excluded.

See [checkpoint062](../../checkpoint-062.md) and [the result index](../evaluation-input-001.json). This supports independent input preservation and three evaluation leaves, not whole-Core evaluation safety, native Rust refinement or production readiness.
