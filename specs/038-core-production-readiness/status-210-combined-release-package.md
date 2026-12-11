# Stage 210 — Combined Journal release-package qualification

The ordinary 0.16.0 release packaging checks pass on the same runtime tree as Stage 209, `b760632c3e5698fda7a040a9da3500a9777db7dd`. The unchanged `scripts/release-check.sh --skip-gates` checked build reproducibility, engine version, clean-environment admit/evaluate/replay, and the conformance archive contents and all ten executable cases. Stage 209 separately supplies the full repository gate on this exact tree. [Quality gate](status-209-combined-journal-qualification.md) · [Package receipt](evidence/release-package210/audit.json)

Two full worktrees built the release with separate initially empty Cargo targets and Zig caches. Network was disabled during both builds and Cargo resolved the musl target from locked inputs. The artifacts from both worktrees are byte-identical. The CLI is x86-64 ELF with no program interpreter or required shared libraries.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| behavior-0.16.0-x86_64-linux-musl | 7,111,952 | `1cd8a04e86476815a9acab8017b9bb4c12c1e08c87596a96c67656edfc206895` |
| behavior-conformance-0.16.0.tar.gz | 549,750 | `36fc807681776c4adab3daab17f51c71134f2579345034c8f35c064f62886d67` |

The runner used the locked Nix package inputs, including Rust 1.98.1, Zig 0.16.0, cargo-zigbuild 0.23.4, GCC 15.3.0 and Z3 4.16.0. Python and jsonschema were taken from the same Nix revision as individual signed substitutes. The setup kept the tool store, caches and targets on the owned data filesystem and mounted the host root read-only during the accepted builds. The pinned linker emitted a warning about a deprecated optimization setting. Raw logs cover that warning and the tool and checkout preflight corrections. [Reproduction inputs](evidence/release-package210/archive-index.json) · [Manifest](evidence/release-package210/release-manifest.json)

Reproduce the subject by composing the pinned PR 47 and PR 48 heads with `git merge-tree --write-tree --merge-base=395c6fc2296cce60b85f1c0f28ec9577437c5292` in that order. The archived `receipts/subject.commit` fixes the original commit object and release timestamp. After confirming the tree identifier and materializing two full worktrees, resolve the locked toolchain, resolve the workspace lockfile for the musl target offline in each worktree and run the archived package runner. The build artifacts stay local. This research result leaves the intended device, whole-source proof and final release acceptance open.
