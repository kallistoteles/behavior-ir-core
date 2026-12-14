# Interleaved resident latency diagnosis on guest ext4

The earlier qualified source meets 65 ms p95 in 0 of its four
diagnostic runs. The archive candidate meets the same threshold in
0 of four. The archive minus qualified p95 differences range
from -2.890 to +6.946 ms across the four comparisons.

The comparison uses the existing optimized endpoints from
`ffd7a12c0109676da6ffe57bc94e182c9dc98901` and
`42003d56d72d38ef83177634b52a956372626cd4`. The schedule alternates which
source starts the four runs for each initial history length. Each run uses the
same guest CPU, ext4 volume and 256-object frozen workload for its history
length. Each of the eight rows contains 128 timed operations after eight
warmups.

| Order | Workload | Source | Complete p50 (ms) | Complete p95 (ms) | Prepare p95 (ms) | Commit with recovery p95 (ms) | Delivery p95 (ms) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 01 | n256-h8 | Earlier qualified source | 58.159 | 75.291 | 13.986 | 54.501 | 7.743 |
| 02 | n256-h8 | Archive candidate | 57.106 | 82.237 | 24.224 | 55.519 | 5.770 |
| 03 | n256-h8 | Archive candidate | 56.731 | 94.569 | 25.256 | 61.472 | 7.132 |
| 04 | n256-h8 | Earlier qualified source | 57.880 | 97.459 | 25.583 | 65.174 | 7.234 |
| 05 | n256-h128 | Archive candidate | 56.624 | 93.574 | 25.009 | 63.537 | 7.209 |
| 06 | n256-h128 | Earlier qualified source | 57.064 | 94.166 | 25.615 | 63.166 | 7.413 |
| 07 | n256-h128 | Earlier qualified source | 56.554 | 95.666 | 25.653 | 64.233 | 7.443 |
| 08 | n256-h128 | Archive candidate | 57.101 | 93.535 | 25.169 | 62.473 | 7.610 |

Complete p50 stays between 56.554 and 58.159 ms.
Archive p95 is higher in 1 comparisons and lower in 3. The
within-source variation and the direction of each difference are visible in
the repeated runs.

Individual phase quantiles describe their own distributions. The raw report
also records the phase times of the operation at the complete p95 rank in
each run. All 6,016 frozen products and all eight restarts match. Each
restart preserves the journal without an append.

The original archive acceptance campaign remains at two of five cells within
65 ms. The interleaved diagnostic compares the two sources within one
measurement period on the guest. The phases include application and storage
work. The evidence leaves the latency acceptance and deployment-device
qualification open.

The [audit](evidence/paired-resident-archive724/paired-audit.json) contains the pair results.
The [evidence index](evidence/paired-resident-archive724/archive-index.json) binds the raw measurements,
endpoint digests, frozen products and recovery receipts. The
[offline verifier](evidence/paired-resident-archive724/verify_packet.py) recomputes all eight
quantiles and compares the reported products with the original manifests.
