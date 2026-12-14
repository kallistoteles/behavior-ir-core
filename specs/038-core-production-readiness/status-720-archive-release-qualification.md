# Archive release candidate qualification on guest ext4

The exact Stage 719 archive candidate misses the frozen 65 ms p95 target
on the tested guest. 2 of 5 measured cells meet the budget, with a highest
p95 of 97.080 ms. The result uses commit `42003d56d72d38ef83177634b52a956372626cd4`
and source tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`.

The [review patch](evidence/archive-release-qualification720/archive-release-candidate.patch)
reconstructs that exact tree from the qualified Stage 699 source. Three Rust files
differ across 1,683 tracked paths. The locked dependencies and canonical test
commands match the previous qualified source. Direct native comparison against
the Stage 700 library agrees byte for byte on all 5,132 text, owned and borrowed
decision cases.

## Qualification results

| Frozen measured trial | Stage 700 p95 (ms) | Stage 720 p95 (ms) | 65 ms target |
| --- | ---: | ---: | --- |
| 02 n2-h8 | 23.161 | 31.655 | Pass |
| 03 n256-h8 | 59.014 | 86.725 | Miss |
| 04 n2-h128 | 23.256 | 27.909 | Pass |
| 05 n256-h128 | 57.378 | 92.597 | Miss |
| 06 n256-h8 | 58.642 | 97.080 | Miss |

The two runs of the 256-object, eight-step case are shown separately in their
scheduled order. Each measured cell uses 128 timed samples after eight warmups.
The original runs took place in separate campaigns. A subsequent interleaved
comparison found that both sources missed 65 ms p95 in all their repeated
256-object runs on the guest. The current report retains the original
source-specific acceptance result. [Interleaved diagnosis](status-724-paired-resident-archive-diagnosis.md)

All 13 canonical quality gates passed on the candidate. The workspace passed
1,797 tests and the external consumer passed
143. The campaign matches 3,721
original products and all 6 fresh-process restarts,
each preserving the journal without an append. The Journal passes nine process
tests and 28 integration tests, with 72 forced worker exits and four injected
error returns. Two independent builds produce byte-identical static x86-64
musl packages. The conformance archive matches 1,192
tracked files, and all 10 packaged conformance cases
pass. The first Journal test setup stopped before running tests because the
owned output directory was missing. The evidence retains the failure and the
directory setup correction.

This qualification uses the guest ext4 filesystem. Power-loss validation on
the intended deployment device and complete actual-source P1–P8
correspondence remain open. The separately published Stage 721 evidence
validator trial uses a different source tree, with scoped mathematical and
native compatibility evidence.

The [evidence index](evidence/archive-release-qualification720/archive-index.json)
binds the raw timings, comparison, test, recovery and package receipts.
The [offline verifier](evidence/archive-release-qualification720/verify_packet.py)
recomputes the frozen p95 decisions and checks that every receipt names the same
source. The [package manifest](evidence/archive-release-qualification720/release-manifest.json)
and [checksums](evidence/archive-release-qualification720/SHA256SUMS) identify
the reproduced release output.
