# Offline review of Core deployment evidence

For the current read-recovery preview at
`955b86227d2c04a648a508381511807786dc9631`, use the reviewer bundled in this
[qualification kit](evidence/release-read-recovery-deployment/qualification-kit.tar.xz). The [deployment commands](evidence/release-read-recovery-deployment/DEPLOYMENT.md) keep the
expected profile separate and record the reviewer exit status.
The [current combined review](evidence/release-read-recovery-review/README.md) also checks these results
with the exact distribution and the device capture evidence.

## Earlier offline review

For runs made with the portable host kit, use the updated
[offline reviewer](evidence/release-cold-host-runtime/verify_host_run.py).
It checks the pinned sandbox paths in each worker receipt and also accepts
the original kit for historical results.

The reviewer checks retained output from the frozen candidate
`42003d56d72d38ef83177634b52a956372626cd4`. It reads the separately pinned
qualification kit and the complete resident and lifecycle result directories.
Python 3.11 or later is sufficient. The reviewer runs without Nix, Core or
write access to either result directory.

```sh
python3 -B verify_host_run.py /path/to/extracted-kit \
    /path/to/core-qualification /path/to/core-lifecycle \
    --host-label your-host-and-storage
```

Set the host label from the recorded deployment setup. Keep both output
directories and the review JSON. The exit code is 0 for consistent evidence
that meets 65 ms p95 on every case, 2 for a consistent latency miss, and 1
for rejected evidence. [Qualification kit and run instructions](evidence/release-candidate-qualification/qualification-kit.md) · [Reviewer](evidence/release-host-review/verify_host_run.py)

The reviewer checks the fixed workload and original product manifests against
the extracted kit. It reads all five measured cases and the smoke case,
including files and receipts from the repeated final case. It compares all
eight observations for every retained operation and recalculates nearest-rank
quantiles over the 128 measured operations per case. The total product interval
must cover decoding, preparation, durable commit with recovery support, and
delivery including the sink flush. It checks each recovery
receipt against the original response bytes and full history identity and
reads every preserved Journal file in the 16 lifecycle cases. It checks the
binding between the two runs, the recorded runtime, mount and CPU assignment.

| Retained guest run | Exact product bindings | Resident restarts | Lifecycle recoveries | Highest p95 |
| --- | ---: | ---: | ---: | ---: |
| Original kit run | 3,721 | 6 | 16 | 61.422 ms |
| Extracted kit run | 3,721 | 6 | 16 | 63.063 ms |

Both datasets contain 682 complete compared operations, including warmups
and smoke. Nine controls changed the expected host, removed the repeated
case, changed p95, changed a resident reply, made a restart receipt fail,
changed Journal bytes, changed a recovered reply, changed the recovery
CPU declaration, or made one warmup decode take longer than the entire operation.
The previous reviewer accepted the inconsistent timing record. The current reviewer
rejects all nine controls. The original guest dataset and the separately extracted
kit dataset both pass with their existing timings.
[Original guest review](evidence/release-host-review/guest-host-review.json) · [Extracted kit review](evidence/release-host-review/packaged-host-review.json) · [Control results](evidence/release-host-review/host-review-controls.json) · [Control runner](evidence/release-host-review/test_host_review.py)

The review establishes the consistency of the retained files and the scoped
latency and process-recovery results. Operator evidence identifies the actual
deployment host and storage configuration. Device interruption qualification
and full P1–P8 correspondence remain open. [Production release decision](release-candidate.md)
