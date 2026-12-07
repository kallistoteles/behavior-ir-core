# Status 132 — borrow complete Store candidate inputs

2026-12-07 · Production-readiness assessment remains open. This comparison removes most of the repeated candidate-construction work identified in [Status 131](status-131.md). The measured complete transitions still exceed the 50/100 ms goals. The task ledger remains at **15 complete and 37 open**.

## Exact memo lookup

The staged change preserves the original format, history, state and store checks and their order. Candidate content still contains the original ten fields. The candidate builds the smaller fields and reserves the original slots for the decision record and read facts. On a hit, it compares both borrowed values and every smaller field with the memo entry. Equal field count and equality at every field imply equal complete JSON. The pinned serde_json value serializer preserves the relevant leaf values and recursively preserves array elements and map entries. Null read facts retain the original empty-object normalization. On a miss, the two full fields are materialized with the original serializer and sent to the same normalizer. The memo still holds only successful results under its existing two-entry and encoded-byte limits.

The hash, evidence and publication checks still execute in their original callers. The candidate changes two staged Store files and relies on the existing Store-owned memo scope. [Staged source patch](inputs/candidate132/borrowed132.patch)

## Direct comparison

New and original Store builds used the same compiled Core and Verify libraries. The comparison covered **246 typed bundle cases** over two real recovered operations, including malformed content, changed histories, supplied transition digests, invalid authorization context, numeric edges, deeper JSON and modified read facts. Cold output, warm output, candidate identity and full errors matched. Across the two fixtures, 26 cases yielded valid candidates and 12 reused the exact original memo object in both implementations. The compiled diagnostic probe exposed the private memo calls only in its two separately built Store artifacts.

| Decision record | Warm original → candidate | No memo original → candidate |
| --- | ---: | ---: |
| 103,448 bytes | 1.685 → 0.133 ms | 11.272 → 8.930 ms |
| 103,751 bytes | 1.691 → 0.150 ms | 12.329 → 9.500 ms |

The accompanying read facts were about 14 KB in each fixture. Times are medians of seven alternating rounds of 48 warm iterations or 8 iterations without a memo. The measured warm interval uses the same shared-candidate return path used by commit. [Probe source](inputs/candidate132/probe132.rs) · [Native receipt](evidence/candidate132/result.json.gz)

## Complete durable endpoint

The endpoint used the two candidate Store changes without diagnostic probe exports. The previous replay endpoint and this endpoint both ran with 256 objects and an initial eight-step history. Each arm reproduced all eight original observations and all **22 non-timing file payloads** byte for byte. Both fresh-process restarts reproduced the same exact response and history without appending another event. An independent index check verified both file sets. The pinned rustfmt check passed for both staged files. [Output comparison](evidence/candidate132/comparison.json)

| Operation | Original complete | Candidate complete | Original commit including recovery | Candidate commit including recovery |
| --- | ---: | ---: | ---: | ---: |
| Finish | 143.17 ms | 135.43 ms | 90.66 ms | 74.85 ms |
| Activate | 162.78 ms | 161.60 ms | 92.85 ms | 117.21 ms |

These sequential two-operation runs constrain the evidence to the exact behavior and observed samples. Commit and delivery varied between arms. The component speedup does not establish a repeatable reduction for the complete operation. The release quantiles, actual-source P1–P8, and independent deployment qualification remain open. Production remains on Native954.

## Reproduction and resource closure

A 128 MiB scratch proposal failed the existing admission limit before compilation. Four closed 131 binaries were copied to a 7,678,360 byte archive, reread and verified against their exact build hashes before 36,036,198 bytes of tmpfs copies were retired. Their source and timing logs remain in place. The first compilation within budget exposed eight missing embedded files in the separate probe overlays. The corrected controller includes the pinned embedded inputs in both overlays and completed within a 92 MiB scratch cap. The exact seven new binaries were also archived and reread locally. [Closed 131 custody](evidence/candidate132/closed-131-custody.json) · [New binary custody](evidence/candidate132/binary-custody.json) · [First failed build](evidence/candidate132/failed-build.json.gz) · [Executed controller](inputs/candidate132/attribute132_retry.py)
