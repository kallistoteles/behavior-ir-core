# Qualify the Core 0.17.0 read-recovery preview

The endpoint is built from `955b86227d2c04a648a508381511807786dc9631`.
Run the frozen LegacySync campaign on the intended x86-64 Linux host and
a dedicated ext4 test volume. Keep the 20 GiB free-space reserve throughout
the campaign, with additional space for the retained results. The host
needs Python 3.11 or later, findmnt, Nix, and bubblewrap with unprivileged
user namespaces.

## Capture the expected deployment before timing

Run these commands from the extracted kit in a Bash shell. Choose the
volume, independent evidence location, operator label and available
worker and controller CPUs first. The campaign directory is on the test
volume. Store the profile and review on independent storage that can
survive interruption of the test device. Keep both directories outside
the kit.

```bash
test_volume=/path/on/intended/ext4
evidence_volume=/path/on/independent/storage
host_label=intended-host
worker_cpu=4
controller_cpus=(6 7)

xargs -r nix-store --realise < nix-runtime-paths.txt
campaign=$(mktemp -d "$test_volume/core-0.17.0.XXXXXXXX")
evidence=$(mktemp -d "$evidence_volume/core-0.17.0.XXXXXXXX")
expected="$evidence/expected-deployment.json"
resident="$campaign/resident"
lifecycle="$campaign/lifecycle"

python3 -B verify_deployment_run.py capture "$campaign" \
  --host-label "$host_label" --worker-cpu "$worker_cpu" \
  --controller-cpus "${controller_cpus[@]}" > "$expected"
```

Continue after capture succeeds. Preserve the expected profile with the
operator's deployment evidence so an independent reviewer can use it
without deriving it from the timed run.

## Run timing and process recovery

```bash
resident_status=0
python3 -B qualify.py "$resident" \
  --host-label "$host_label" --worker-cpu "$worker_cpu" \
  --controller-cpus "${controller_cpus[@]}" || resident_status=$?
printf '%s\n' "$resident_status" > "$evidence/resident.exit"
```

Exit 0 means the five frozen trials met 65 ms p95 and the exact product
and recovery checks passed. Exit 2 with a complete `results.json` retains
a campaign with a latency miss. Run lifecycle recovery after a timing
result whose `results.json` has status `passed_scoped_exactness`. Other
outcomes require resolving the reported environment or execution failure.

```bash
python3 -B qualify_lifecycle.py "$resident" "$lifecycle"
```

## Review the retained files

After lifecycle recovery succeeds, review both directories using the
separately captured profile. The reviewer can read the original kit and
campaign offline.

```bash
review_status=0
python3 -B verify_deployment_run.py review . "$resident" "$lifecycle" \
  --expected-deployment "$expected" > "$evidence/host-review.json" || review_status=$?
printf '%s\n' "$review_status" > "$evidence/host-review.exit"
```

Preserve the complete campaign directory on independent storage before
the device interruption campaign, and use the same expected profile for
its review. Host review status 0 confirms the resident and process-recovery
checks and the five timing results. Status 2 confirms a consistent latency
miss, and status 1 rejects the evidence. The production decision also
requires the physical interruption campaign on the selected device,
complete source correspondence and independent final acceptance.
