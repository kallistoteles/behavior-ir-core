# Reproduction and evidence

The bounded037 investigation ended **Rework**, not kernel-proof acceptance. Read report.md and evidence/assessment.json first.

## Native library

With stable Rust compatible with edition2024, from the repository root:

```sh
cargo test --locked --offline --manifest-path experiments/kernel037/Cargo.toml
cargo fmt --manifest-path experiments/kernel037/Cargo.toml -- --check
cargo clippy --locked --offline --manifest-path experiments/kernel037/Cargo.toml --all-targets -- -D warnings
```

There are no third-party crate dependencies. Thirteen finite contract tests cover stages, errors, changed/repeated behavior, frame, structural admission and a64-transition independent view recount. This does not prove arbitrary-input correctness. The canonical repository scripts/gates.sh was also actually attempted and remains blocked, as recorded in report.md.

## Review exact historical subjects

- inputs/allocation.json and profile.json are the prospective allocation/profile; inputs/tools.json binds reused binaries and generic model sources.
- evidence/closure-checks.json binds terminal records, actual tool hashes and the retained source-snapshot mapping. Every *-source.json index has a corresponding evidence/source-snapshots/<step>/ input tree; compare SHA256/byte lengths from the index. Generated Cargo.lock files are build outputs; the tested dependency-free lock is retained in the crate.
- evidence/extraction-final/kernel.llbc and Kernel.lean are the final actual raw IR and generated source; source-inventory.json classifies source functions, calls, compiler glue and foreign models without admitting an unproved proof closure.
- inputs/control-contract.json defines the exact eight native source mutations and benign comment. native-controls.json records substantive compiled test results; each real mutated source and test log is retained. These do not satisfy formal proof controls.
- evidence/proof-stop.json and actual generated-compile-001/generated-direct-001 logs record the missing SDK .ir failures. No ProofRoot/accepted expected-roots/axiom/fresh-kernel result exists.

## Historical recorder

run_gate.py is host-bound to the frozen037 paths/tools/profile, uses write-once step names and enforces cumulative allocation from actual goal creation. Its implemented commands are smoke, native, fmt, clippy, extract, translate, lean and canonical, each with an unused step name; native optionally names a frozen native mutation, translate names its extraction step, and lean names a prepared project module. It is not a reusable allocation reset. A future supervised experiment needs a new prospective allocation and qualified tools. Missing retained SDK imports cannot be silently restored as accepted proof evidence.

The copied source-context recorder/storage files are scientific provenance, not alternate production modules or a new proof toolchain. No external links, messages or product publication were performed beyond the authorized Git research branch.
