# Core037 normalized kernel — research result

**Rework. Not a formally verified or production-ready Core.** The actual dependency-free stable-Rust library implements normalized LD8 finish and private maintained counts. Thirteen native tests pass, eight wrong-source variants fail the tests, and a comment-only variant passes. Complete actual source extraction/translation succeeds.

General source exactness and view laws are **not proved**: the reused Lean SDK cannot import required runtime artifacts. The complete workspace gate also remains blocked on an unavailable offline dependency. See [the result](../../specs/037-native-kernel-exactness/report.md) and [the frozen profile](../../specs/037-native-kernel-exactness/contracts/profile.md).

The kernel never publishes state or grants history/Safety authority. It uses recursive list scans/copies as a correctness reference, with adequate memory/stack assumptions. No performance result or arbitrary-input theorem is implied by native tests.

Reproduce the native library checks with a compatible stable Rust installation:

```sh
cargo test --locked --offline --manifest-path experiments/kernel037/Cargo.toml
cargo fmt --manifest-path experiments/kernel037/Cargo.toml -- --check
cargo clippy --locked --offline --manifest-path experiments/kernel037/Cargo.toml --all-targets -- -D warnings
```

The retained run_gate.py is the host-bound scientific recorder for the historical allocation; it rejects reused run names and exhausted cumulative allocations. Reproducing the complete extraction/proof experiment requires the explicitly bound tools and a new prospective allocation, not resetting this one.
