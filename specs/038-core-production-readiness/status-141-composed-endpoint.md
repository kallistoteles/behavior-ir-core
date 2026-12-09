# The handoff runs through the complete endpoint

The endpoint ran both paths from the same compiled executable with 256 objects, eight initial history steps, and two measured actions per path. The observation harness compared all eight original products for each measured action. Each path reproduced all 22 non-timing files from the retained reference exactly. Two fresh processes recovered the original response and exact history at position 10 without appending an event. [Run receipt](evidence/endpoint141/run.json.gz) · [Raw output](evidence/endpoint141/raw.stdout.txt) · [Forwarded output](evidence/endpoint141/handoff.stdout.txt)

The endpoint's capture wrapper previously relied on the default commit method. The revised wrapper forwards the checked digest explicitly when selected and preserves the same captured arguments. The ordinary path forwarded zero transitions. The handoff path forwarded all ten transitions, including establishment history. This verifies that the complete endpoint exercised the new path. [Capture change](inputs/endpoint141/capture-routing.patch)

| Action | Ordinary path complete | Handoff complete | Ordinary commit and recovery | Handoff commit and recovery |
| --- | ---: | ---: | ---: | ---: |
| Finish | 67.05 ms | 61.45 ms | 42.30 ms | 36.52 ms |
| Activate | 64.63 ms | 60.51 ms | 40.69 ms | 36.32 ms |

These are two diagnostic observations per path on tmpfs with the same optimization-level-1 Store library. The timed interval includes the native publication and response delivery code. The required ext4 workload, repeated latency distribution, and disk-backed recovery qualification remain open.

The initial replay hit the existing owned-path guard. The successful replay mounted the same tmpfs storage at an allowed path inside the test namespace and reused the compiled binary. Three closed executable copies totaling 31,854,616 bytes were reclaimed after verifying exact restorable archives. The prior endpoint remains in its existing archive, and the two newer compressed copies remain in owned tmpfs. [Build and initial replay receipt](evidence/endpoint141/build.json.gz) · [Replay controller](inputs/endpoint141/run_only.py) · [Artifact custody](evidence/endpoint141/custody.json)
