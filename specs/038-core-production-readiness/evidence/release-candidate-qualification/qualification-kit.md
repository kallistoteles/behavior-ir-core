# Frozen Core resident qualification

Run this kit on the intended deployment host and ext4 volume. It uses the
original uninstrumented endpoint from Core candidate `42003d56d72d38ef83177634b52a956372626cd4`.
The endpoint validates all eight original products and performs the existing
journal and delivery barriers. A fresh process verifies each workload's
final response and journal without appending an event.

The kit requires x86-64 Linux, Nix, Python 3.11 or later, `findmnt` and
`bwrap` with unprivileged user namespaces. The recorded Nix runtime paths
and library bytes are checked before any sample is taken. Restore the exact
runtime paths from the approved Nix store or cache if they are missing.

```sh
nix-store --realise $(cat nix-runtime-paths.txt)
python3 -B qualify.py /path/on/deployment/ext4/core-qualification \
    --host-label your-host-and-storage --worker-cpu 4 --controller-cpus 6 7
```

Choose CPU IDs available on the target machine before running. Put the output
in a new directory on the intended ext4 volume, with at least 20 GiB available.
The run holds one worker on its declared CPU, keeps the controller off that CPU,
and records the affinities, mount, runtime bindings and raw results.

The run returns `0` when the exactness and restart checks pass and all five
measured cases reach p95 ≤ 65 ms. It returns `2` when the entire campaign
completes but a latency case misses the target, and `1` for setup or execution
failure. Inspect `results.json` and retain the complete output directory. The
smoke test runs before the five measured cases. The five retain eight warmups
and 128 timed operations each.

Process restart verification covers the original observations and journal
continuation. Device interruption testing and P1–P8 source correspondence
remain separate production acceptance requirements.

## Verify recovery across the session lifetime

Use the completed resident campaign as input. Keep its original output in
place. The second command uses the recorded worker and controller CPUs and
checks the resident outputs against the original frozen manifests.

```sh
python3 -B qualify_lifecycle.py /path/on/deployment/ext4/core-qualification \
    /path/on/deployment/ext4/core-lifecycle
```

The runner copies the exact journal and recovery support for each prefix into
a separate directory. It starts a fresh process after 1, 8, 32 and 128
operations for each of the four distinct population and history pairs. Each
restart must reproduce the original response bytes and preserve all journal
file names and bytes. It records startup costs, cumulative operation times,
recovery time, sampled process memory, and journal storage. A short process may
finish between memory samples.

Retain both output directories. A completed resident campaign with a latency
miss can still supply evidence for the lifecycle checks. The latency verdict
remains in the resident result. These are fresh process checks under normal
filesystem cache conditions. Device interruption and the fault scenarios
described in the deployment runbook require separate evidence.


## Review the retained files

Use the separately published [offline reviewer](../release-host-review/verify_host_run.py)
with the extracted qualification kit and both output directories. Supply the
same operator identifier from the independently recorded deployment setup.

```sh
python3 -B verify_host_run.py /path/to/extracted-kit \
    /path/to/core-qualification /path/to/core-lifecycle \
    --host-label your-host-and-storage
```

The reviewer needs only Python 3.11 or later. It returns 0 for consistent
evidence meeting the latency target, 2 for a consistent latency miss, and
1 for rejected evidence. Keep its JSON alongside the raw output directories.
[Checks and guest results](../../release-host-review.md)
