# Stage 219 — Recovery of the exact-document Journal candidate

The hardened Journal candidate `ebc8b1256d3907aafe90f78db8ee03a8472f75da` recovered the original products from 188 reconstructed ext4 images. Native recovery used the public Store and Session interfaces in fresh processes. An independent userspace replayer matched the reconstructed image digests. [Audit](evidence/guarded-journal-recovery219/audit.json) · [Raw captures and reproduction inputs](evidence/guarded-journal-recovery219/archive-index.json)

| Publication | Matched images |
| --- | ---: |
| Legacy creation | 36 |
| V2 creation | 36 |
| Ordinary action | 34 |
| Signed migration | 82 |

The ordinary action exercises 16 prefixes with no support or event, 16 with only the original support, and 2 with both support and the event. The support-only case retries once and delivers the original response. Fresh recovery from an accepted event delivers the original response without an append. The signed migration includes 48 incomplete-write selections in addition to the complete block prefixes. Ten negative controls preserve their expected refusal outcomes.

Ten original files and independent reference products match the earlier captures byte for byte. The controller used local ext4 in a guest, disposable loop images and kernel write logging. The intended device and interruption model remain open, together with full P5 and current-candidate resident latency qualification at p95 ≤ 65 ms per frozen cell. [Guard fix](status-218-exact-journal-document-guard.md) · [Earlier recovery evidence](status-211-combined-initialization-recovery.md)
