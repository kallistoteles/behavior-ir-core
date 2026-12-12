# Stage 294 — Integrated release disk recovery

The qualified projection release `ae316a7ae4d1e1a6d19cdbce369498aabdff9095` recovers the original products from 188 reconstructed ext4 images. The compiled probes link the exact release libraries and exercise the public Store and Session interfaces in fresh processes. An independent userspace replayer reconstructs the same image digests. [Audit](evidence/integrated-release-disk-recovery294/audit.json) · [Raw captures and reproduction inputs](evidence/integrated-release-disk-recovery294/archive-index.json) · [Release qualification](status-262-integrated-projection-release-validation.md)

| Publication | Matched images |
| --- | ---: |
| Legacy creation | 36 |
| V2 creation | 36 |
| Ordinary action | 34 |
| Signed migration | 82 |

The ordinary action covers 16 prefixes with neither support nor event, 16 with only the original support and 2 with both. A support-only case retries once and delivers the original response. An accepted event recovers the original response without an append. The signed migration includes 48 incomplete-write selections. All ten refusal controls and ten original observed products match the earlier results.

The controller used disposable loop images and kernel write logging in a KVM guest on ext4. The intended physical deployment, its power-loss behavior and the full source correspondence for publication and recovery remain open. [Earlier guarded candidate](status-219-guarded-journal-disk-recovery.md) · [Production-readiness ledger](readiness.md)
