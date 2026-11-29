# Core037 normalized source kernel

**The normalized LD8finish source-proof gate passed.** The411-line dependency-free Rust library has seven general actual-source roots checked against an independent model, exact expected types, transitive axioms and a fresh default kernel. Nine wrong rebuilt/reextracted source variants reject; equivalent source accepts.

Read [the current report](../../specs/037-native-kernel-exactness/recovery-001-report.md), [scope](../../specs/037-native-kernel-exactness/contracts/profile.md), and [reproduction](../../specs/037-native-kernel-exactness/recovery-001-reproduction.md). Whole Core, native/legacy admission equivalence, publication/history/durability, production integration and latency targets remain separate. Full canonical quality did not complete.

The kernel grants no authority or publication. Lists/scans/copies are a correctness reference with explicit adequate-resource and pinned compiler/extractor/primitive assumptions. The old [Rework report](../../specs/037-native-kernel-exactness/report.md) is historical.

```sh
cargo test --locked --offline --manifest-path experiments/kernel037/Cargo.toml
cargo fmt --manifest-path experiments/kernel037/Cargo.toml -- --check
cargo clippy --locked --offline --manifest-path experiments/kernel037/Cargo.toml --all-targets -- -D warnings
```
