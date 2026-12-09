# The replay patch matches the original in 94 cases

The original and candidate Core libraries were linked into one comparison executable. Across the two retained 256-object fixtures, all 94 cases produced equal complete compared outcomes, including 42 explicit errors. The cases exercised a matching retained evaluation, an absent hint, a different parent epoch, a different request, and malformed, duplicate or deep inputs. Successful decision comparisons included the decision, diagnostics, facts, and observed fields. [Comparison source](inputs/replay144/compare.rs) · [Native results](evidence/replay144/paired.json.gz)

| Retained invocation check | Original median | Candidate median | Median paired saving |
| --- | ---: | ---: | ---: |
| Finish | 9.75 ms | 9.01 ms | 0.74 ms |
| Activate | 9.03 ms | 8.15 ms | 0.81 ms |

Each diagnostic timing used seven alternating rounds of eight iterations. The candidate was faster in seven finish rounds and six activate rounds. Differences on the separately measured decision and different-epoch paths were smaller. These results time replay rather than a full transition. They establish the cost of the local reuse on the tested inputs. [Timing comparison](evidence/replay144/crosscheck.json)

One of forty staged Core files differed from the pinned baseline, and it matched the published patch exactly. The first compile lacked Cargo's version stamp. The next compiled Core successfully, and its probe link required the pinned serde_json library rather than metadata alone. The final link reused the validated Core artifact. An independent check bound both linked artifacts to the compile receipt and corrected a misplaced fixture reference in the link controller's metadata. [Compile receipt](evidence/replay144/compiled-core.json.gz) · [Link receipt](evidence/replay144/paired.json.gz)

The scoped run reclaimed about 26 MB of net scratch space by verifying compressed copies of four closed artifacts before retiring their uncompressed copies. The native comparison supports this local replay change. Complete source correspondence, the composed release matrix and its 50/100 ms latency targets remain open. [Artifact custody](evidence/replay144/custody.json)
