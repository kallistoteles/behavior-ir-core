# Guest qualification of the verified graph release variant

The release variant uses exact tree `4e4d08f01c3e906771434fac7e30c6c6325212ba` and the single graph patch from [Stage 537](status-537-release-graph-integration.md). All 13 unchanged canonical gates pass. The workspace records 1,797 passes and the external consumer records 143. The qualification preserves the initial stopped debug build receipt and the final run with the pinned release profile.

The complete resident transition meets the 65 ms p95 criterion in **2 of 5** cohorts on the ext4 guest. Every cohort has 128 measured operations after eight warmups. The interval ends after durable commit and performed response delivery. The six campaign runs match the frozen full observations, responses, journal and history identities, and each restores the original response in a fresh process without appending.

| Cohort | Objects | Initial events | p50 (ms) | p95 (ms) | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| 02-n2-h8-candidate | 2 | 8 | 22.89 | 34.13 | Pass |
| 03-n256-h8-candidate | 256 | 8 | 60.02 | 72.51 | Miss |
| 04-n2-h128-candidate | 2 | 128 | 22.67 | 44.38 | Pass |
| 05-n256-h128-candidate | 256 | 128 | 58.19 | 80.22 | Miss |
| 06-n256-h8-candidate | 256 | 8 | 59.04 | 68.95 | Miss |

All 16 lifecycle controls and all 16 additional fresh-process recoveries preserve the expected outcomes. The latter cover prefixes after 1, 8, 32 and 128 operations at each population and history size. Journals match name for name and byte for byte before and after each recovery. The independent audit rejects five bad-evidence controls across each of the 16 prefixes. The prefix at 256 objects, eight initial events and eight operations overlapped a short Lean compilation. Its restart time is diagnostic.

Two offline builds of the exact source produce byte-identical static Linux x86-64 packages. The release checker runs the package outside the checkout and executes the current binding conformance cases. Package and measurement checks can be recomputed from the published archive. [Evidence verifier](evidence/graph-release-qualification538/verify_packet.py)

This qualification covers the captured guest profile and the graph source and proof scope from Stage 537. The intended storage deployment, power-loss qualification and whole-Core source correspondence remain open. [Production-readiness assessment](readiness.md)
