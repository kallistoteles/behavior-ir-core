# Core038 status 128

The existing Native954 release executable completed another two
256-object operations, with eight initial history steps. The profiled
operation intervals were 165.612 ms for finish and 143.714 ms for
activate. The run matched the 22 retained non-timing file payloads
from 127 and recovered the last response in a fresh process without
appending history.
[Native profile receipt](evidence/endpoint128/profile.json).

Linux CPU-clock samples capture user-mode leaf instruction addresses
from the actual benchmark child. The exact executable and libc
mappings identify their address ranges. The attribution uses GNU
symbol names and a second address lookup checked two named hot
locations. The phase windows use the reference helper's return,
response file and directory syncs, the later journal read, and the
native phase durations. The windows are conditional on a steady
realtime clock. The verifier rejects a foreign PID in a sample and a
missing response anchor.
[Attribution and all phase leaf counts](evidence/endpoint128/attribution.json),
[raw sample stream](evidence/endpoint128/cpu-records.raw.gz),
[clock anchors](evidence/endpoint128/syscalls.txt),
[Linux sampling interface](https://man7.org/linux/man-pages/man2/perf_event_open.2.html).

The whole process yielded 4,037 samples. The guarded interiors of the
two prepare phases contained 46 samples and commit with recovery
contained 121. The counts below are disjoint categories based on
resolved leaf names. The JSON tree category covers B-tree functions
whose names include the JSON value type.

| Resolved leaf category | Prepare | Commit with recovery |
| --- | ---: | ---: |
| SHA-256 compression | 5 | 13 |
| Serde JSON outside JSON tree functions | 8 | 19 |
| B-tree functions on JSON values | 5 | 19 |
| Unresolved libc leaf | 15 | 51 |

These are diagnostic counts under tracing and sampling. The libc
dynamic symbol table leaves those 66 samples unresolved. Phase counts
describe the interior windows and exclude other execution such as
history setup, reference computation and observation audit. The
first trace attempted to retain every open call and reached its
temporary cap. Its stopped receipt is retained. The successful run
traced only file and directory sync, rename and process waits.
[Stopped trace](evidence/endpoint128/stopped.json).

A separate native probe used the exact current canonical module,
the recorded release dependencies and both original response files.
For the 104,332 and 104,770-byte responses, the original strict decode
took about 1.15 ms. The existing checked-value borrow took 0.048 to
0.049 ms. Borrowing and then making an owned copy took 0.800 to
0.804 ms. These are medians of seven rounds of 64 iterations, with
rotating measurement order. Each fixture matches the full decoded
value. The probe checks five boundary cases including floats, depth
fallback, Unicode and extreme integers. It also checks duplicate
rejection by the original text decoder and catches a mismatched
text/value pair with the exact comparison.
[Native probe](evidence/endpoint128/borrow.json) and
[comparison source](inputs/endpoint128/borrow128.rs).

Borrowing requires the same immutable internal value that supplied the
bytes. One isolated decode has about 1.1 ms of measured reuse
opportunity. Preparing a complete transition still includes header,
semantic and evidence checks, representation work and durability.
This experiment leaves source integration and the complete latency
target open. The production implementation was unchanged.

Two duplicate sets of the 127 non-timing products were retired after
verifying the retained third set byte for byte. The restoration map
preserves the original names and metadata. The 83 allocation retains
the original cumulative clock and extends eligibility by 7,200 seconds,
with the existing physical limits.
[Custody and restored paths](evidence/endpoint128/restore-map.json),
[allocation](evidence/allocation-phase83-admission001.json).

The readiness ledger stays at 15 complete and 37 open.
[Current readiness assessment](readiness.md).
