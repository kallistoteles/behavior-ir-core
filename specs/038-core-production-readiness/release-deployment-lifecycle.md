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

## Program and policy admission costs

Two serial guest runs each measured 43 cells, with eight recorded
warmups and 128 measured calls in each cell. The workload covers five
wire versions, a rejected derived dependency cycle, builder cases with
one and 128 entity declarations, accepted and rejected migrations, and
an archived execution and evidence policy pair.

The distributed CLI measures process launch, file reads, admission and
complete output capture. The resident harness links the exact optimized
musl libraries from the locked release build. It starts with the input
already in memory and measures the indicated public operation and its
returned product. Separate cells record predecoded wire admission,
report encoding, builder completion, and migration with preadmitted
modules. The policy cell parses the two original policy documents,
checks their recorded link and emits their complete canonical documents.

Every sample checked the complete product and exit code against the
previously published CLI or the archived policy documents. Each run
preserved all 5,848 comparisons, including warmups, and every raw
timing. Both ran on guest CPU 4. Values are diagnostic nearest-rank
p95 in milliseconds. Each cell has its own independent samples.

| Operation | Run 1 p95 (ms) | Run 2 p95 (ms) |
| --- | ---: | ---: |
| 0.6 module via the packaged CLI | 5.864 | 6.035 |
| 0.6 module from JSON, resident | 5.995 | 6.066 |
| 0.6 module from decoded wire, resident | 1.798 | 1.807 |
| 0.6 admission report encoding only | 0.059 | 0.055 |
| 0.8 module from JSON, resident | 0.464 | 0.480 |
| 128 declarations, builder construction and finish | 2.429 | 2.426 |
| Migration including both module admissions | 3.296 | 3.323 |
| Migration with both modules already admitted | 1.204 | 1.194 |
| Archived execution and evidence policy pair | 0.282 | 0.280 |

The largest measured p95 across either run was 6.066 ms. These
intervals describe admission and encoding. The 65 ms release gate
applies to the full resident durable transition. The deployment host,
standalone read-document admission, remaining admission combinations,
and other lifecycle cost categories retain their existing qualification
requirements.

The archive contains the frozen workload, original outputs, raw
per-call timings, compile receipt and resident worker. The verifier
recomputes all quantiles from the raw rows and checks the exact
frozen release candidate and inputs. It can be run with Python 3.
To repeat the timed campaign, use the candidate CLI with its original
checksum and the worker in the archive. Choose a CPU available on the
measurement host.

```bash
python3 -B verify-admission-costs.py admission-costs.tar.xz admission-costs.json
tar -xJf admission-costs.tar.xz
python3 -B campaign.py measure frozen rerun --cli /path/to/behavior --worker ./admission_worker --cpu 4
```

[Reproduction archive](evidence/release-admission-costs/admission-costs.tar.xz) ·
[Manifest](evidence/release-admission-costs/admission-costs.json) ·
[Verifier](evidence/release-admission-costs/verify-admission-costs.py)
