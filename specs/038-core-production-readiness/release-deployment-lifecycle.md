# Portable Core lifecycle qualification

The deployment kit now runs the resident campaign and the four recovery lengths
from the same archive. The recovery command uses the recorded volume and CPU
placement, rechecks each resident workload against its frozen original products,
and starts a fresh process for each copied prefix. The release executable and
the accepted 65 ms p95 criterion are the same as in the resident campaign.
[Run instructions](evidence/release-candidate-qualification/qualification-kit.md)

## Guest result

The unpacked archive also passed all five resident workloads on the same guest
volume. Its highest p95 was 63.063 ms against the 65 ms limit. That run matched
all 3,721 original product bindings and all 16 lifecycle restarts. The earlier
resident campaign and its misses remain part of the release record.
[Resident qualification history](release-candidate.md#earlier-resident-performance-on-guest-cpu-0)

The exact candidate `42003d56d72d38ef83177634b52a956372626cd4` recovered the
original response bytes in all 16 cases and preserved every journal file name
and byte. Four controls confirmed that the checker refuses changed recovered products or outcomes. Times below measure a fresh process's native recovery on guest
ext4 with normal filesystem cache conditions.

| Objects | Initial events | After 1 (s) | After 8 (s) | After 32 (s) | After 128 (s) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 0.057 | 0.098 | 0.176 | 0.553 |
| 256 | 8 | 1.072 | 1.539 | 3.141 | 9.120 |
| 2 | 128 | 0.555 | 0.563 | 0.652 | 1.052 |
| 256 | 128 | 9.090 | 9.220 | 10.485 | 17.030 |

Session establishment and the cumulative first 1, 8, 32 and 128 operations
are recorded separately. With 256 objects and 128 initial events, establishment
took 7.956 seconds and the first 128 resident operations took 7.118 seconds
in total. At that prefix the journal held 73.5 MB of logical files and sampled
recovery high-water RSS reached 290 MiB. One 57 ms restart finished before the
runner obtained a memory sample.
[Guest receipts and offline audit](evidence/release-candidate-qualification/lifecycle-guest-evidence.tar.xz) · [Result and checksums](evidence/release-candidate-qualification/lifecycle-guest-result.json)

The intended deployment host still needs to pass the resident campaign and
qualify its storage under the declared interruption model. The fault scenarios
and whole-source correspondence remain governed by the release criteria.
[Release decision](release-candidate.md)
