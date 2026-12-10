# Stage 169 — One-pass Journal encoding trial

The candidate saved about 0.8 ms in isolated recovery-support publication. The complete transition was slower in the paired run. The file-backed release candidate keeps its existing encoder.

## Change and exactness

The normal Journal writer already serializes a typed value to JSON, checks for floats, and then checks whether the strict reader can reuse that shallow value. The trial uses the existing shallow reader predicate to cover both checks when it succeeds. When the predicate fails, the original canonical encoder runs, and the original strict text codec receives those same bytes after the size and destination checks. The patch changes only `publish_document`. The physical writer, reader and synchronization calls are identical in both builds. [Tested patch](evidence/journal169/candidate.patch) · [Build and input binding](evidence/journal169/build.json.gz)

The native controls compare five accepted encodings byte for byte, including Unicode, signed and unsigned integer limits, retries, the conservative 64-container boundary, and deeper content that the original reader accepts. They also match three rejection results exactly. The float points to its original JSON path, an over-depth value keeps its original codec error, and an oversized deep value reports the size limit first. The Lean model proves that the abstract shallow predicate excludes floating-point leaves. A second theorem proves equal publication outcomes given equal serialization and fallback decoding. Its independent type check passed, and the false float-shortcut and error-order claims were rejected. These model laws retain their serializer and representation premises. [Native controls](evidence/journal169/controls.json.gz) · [Controller, controls and Lean sources](evidence/journal169/drivers-and-proof.tar.gz)

## Measurements

| Isolated support-publication order | p50 (ms) | p95 (ms) |
| --- | ---: | ---: |
| Baseline | 4.36 | 4.61 |
| Candidate | 3.53 | 3.88 |
| Candidate | 3.58 | 3.83 |
| Baseline | 4.36 | 4.93 |

Each isolated run has 32 measured publications after eight recorded warmups. All four runs wrote the same canonical bytes for every original operation. The interval includes the actual native Journal support write and its sync calls on tmpfs. [Isolated raw samples](evidence/journal169/publications.json.gz)

| Complete reply, 256 objects and 8 prior steps | p50 (ms) | p95 (ms) | Fresh process recovery (s) |
| --- | ---: | ---: | ---: |
| Baseline | 45.64 | 49.62 | 13.88 |
| Candidate | 48.35 | 52.99 | 14.24 |

Each full arm ran 128 measured operations after eight warmups. Both arms matched all eight original observation values on every operation and all 692 previously archived products. Each fresh process recovered the original response without an append. The baseline ran first and the full comparison is a single pair. It supplies no end-to-end speedup to justify taking this patch into the release candidate. [Baseline raw rows](evidence/journal169/baseline-timings.json.gz) · [Candidate raw rows](evidence/journal169/candidate-timings.json.gz) · [Independent recheck](evidence/journal169/audit.json.gz)

The tested patch is retained with the research evidence. Its explicit serializer-error closure also needs the standard Rustfmt layout before any future code submission. The physical workload still requires the frozen ext4 profile, its disk reserves and an active allocation. Full source correspondence, physical durability and production qualification remain open. [Diagnostic resource profile](evidence/journal169/profile.json) · [Physical admission](evidence/resident165/admission.json)
