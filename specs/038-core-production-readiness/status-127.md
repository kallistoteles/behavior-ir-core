# Core038 status 127

A fresh run of the existing 079 release executable on the
256-object, eight-step history fixture reproduced the complete
transition latency miss. The two operations took 150.468 and
171.663 ms. Complete prepare took 24.400 to 28.404 ms and commit
with recovery took 115.796 to 121.880 ms. All eight original
observations matched the independent in-memory execution for each
operation. A separate process recovered the exact last response
with no appended history. The executable and all 1,631 Native and
120 external model inputs matched the closed 079 build before and
after execution.
[Untraced run](evidence/endpoint127/baseline.json).

Two traced runs used the same executable and fixture. All
22 non-timing file paths and payloads matched the untraced run.
The trace pairs each staged file sync with its rename and the
following directory sync. The response has its own file and
directory sync. The separate observer reads and syncs the
committed journal after delivery, outside the measured product
interval. The first trace wrapper expected only one file and
directory pair per transition. Its post-run classification failed
on the extra observer pair. The native run and actual restart
both succeeded. The corrected wrapper ran again. A separate
checker decoded both raw traces and agreed with the partition on
the second. The controls reject a missing barrier and a reread
labelled as a second publication.
[First trace and failed wrapper](evidence/endpoint127/first-trace.json),
[confirmed trace](evidence/endpoint127/confirmed-trace.json),
[separate attribution](evidence/endpoint127/attribution.json).

All values are milliseconds. The last column subtracts only the
three measured product sync intervals from each traced complete
interval. The separate observer sync is listed for reference.

| Traced action | Complete | Recovery-support sync | Transition-publication sync | Response sync | Observer sync | Complete less product sync |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First finish | 215.949 | 25.072 | 29.438 | 43.402 | 6.413 | 118.037 |
| First activate | 167.544 | 16.807 | 25.673 | 9.520 | 20.248 | 115.544 |
| Second finish | 167.210 | 17.766 | 14.168 | 22.066 | 5.430 | 113.210 |
| Second activate | 182.327 | 35.746 | 15.520 | 15.141 | 6.258 | 115.920 |

The traced subtraction describes these operations on this machine.
It includes scheduling and trace overhead outside the sync calls,
along with serialization, validation and other work. It is an
elapsed-time accounting exercise. The product still needs changes
to its other measured intervals and qualification of the durability
path on the intended deployment. The 078 instrumented run locates
material work in candidate normalization, provenance capture and
rederivation. Their current exact costs require a source-bound
profile on the same Native release.
[First raw trace](evidence/endpoint127/first-trace-syscalls.txt),
[confirmed raw trace](evidence/endpoint127/confirmed-trace-syscalls.txt).

A closed 116 library snapshot was archived losslessly across the
two owned filesystems and verified before retiring its raw copy.
The archive preserves the exact original path and metadata for
restoration. It released 16,645,128 apparent bytes on the root
filesystem while using 2,494,000 bytes for the compressed payload
on the data filesystem. The production executable and source
were unchanged.
[Custody evidence](evidence/endpoint127/custody.json).

These observations leave FR-012 and the release gates open.
The readiness ledger stays at 15 complete and 37 open.
[Current readiness assessment](readiness.md).
