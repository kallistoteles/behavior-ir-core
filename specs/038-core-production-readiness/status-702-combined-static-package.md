# Reproducible static package on the combined candidate

Two independent clean target builds produced byte-identical release artifacts for `ffd7a12c0109676da6ffe57bc94e182c9dc98901`, tree `6913f619654afcaf8783ce6852f19f547fb37020`. The x86-64 musl CLI is static and starts in a clean environment. A separate check matched all 1,192 files in the packaged conformance archive to tracked source bytes and verified the ten packaged conformance outcomes. The release manifest and checksums identify the candidate and the exact binary and archive.

The first packaging attempt stopped when Git tried to traverse an unavailable parent. The successful retry used two explicitly shallow checkouts at the same candidate commit. The candidate tree, build timestamp, release scripts and pinned toolchain were preserved.

The package, all 13 repository gates, all five resident p95 cells and the 37 Journal recovery tests now share one exact candidate. Intended-device power-loss qualification and full production proof obligations remain open.

[Release manifest](evidence/combined-package702/release-manifest.json) · [SHA-256 checksums](evidence/combined-package702/SHA256SUMS) · [Evidence manifest](evidence/combined-package702/archive-index.json) · [Packet verifier](evidence/combined-package702/verify_packet.py) · [Production readiness assessment](readiness.md)
