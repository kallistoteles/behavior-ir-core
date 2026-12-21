# Reproduce the corrected candidate evidence

This check reads repository objects at evidence commit
`a3b974056804e9c50daf5265c40e78e4736d4888`. It restores the corrected
1,687-file candidate into a new checkout and verifies the four release
files supplied by the reviewer against the published manifest and locked
build receipt. It reruns the archived CLI comparisons, compiler and Lean
checks, and guest measurement calculations. The derived corpus uses the
candidate CLI for all 16 original records and four replay refusals.

Use a new directory and a Git repository containing the evidence commit.
A partial clone can fetch the pinned evidence objects from its existing
remote. A populated clone can run offline. The restoration and package
comparison require Python 3.11 or later and Git.

Prepare the four release files in an otherwise empty directory by
following the candidate's locked build instructions. The two older
CLI files are the v0.12.0 executable and the original frozen 0.16.0
candidate executable. The archived replay checker verifies all three
CLI identities and the solver binding. It uses Lean 4.36.0-rc2 for the
archived replay proof and Lean 4.30.0 for the newer scopes.
[Lean 4.36.0-rc2 release](https://github.com/leanprover/lean4/releases/tag/v4.36.0-rc2)

~~~sh
python3 -B verify_candidate.py \
  --repo /path/to/evidence-repository \
  --work /path/on/ext4/new-audit-directory \
  --dist /path/to/corrected-release-files \
  --lean /path/to/lean-4.30.0/bin/lean \
  --legacy-lean /path/to/lean-4.36.0-rc2/bin/lean \
  --v012 /path/to/behavior-v0.12.0 \
  --earlier-cli /path/to/frozen-earlier-behavior \
  --solver /path/to/pinned-z3 \
  --native-deps /path/to/corrected-endpoint-target/release/deps
~~~

With `--native-deps`, run inside the pinned Rust shell with the candidate's
cached Cargo dependencies and pinned strace on PATH. The command rebuilds
the composed Rust fixture and repeats the Journal syscall checks on an
owned ext4 directory. Those checks use the actual Journal adapter and the
optimized libraries selected for the release endpoint. Without the flag,
the command verifies the archived Journal receipts and reports that it
used those receipts for the native syscall evidence.

Compare the full run's stdout with results.json. The result retains the
latency misses and the recovery verdicts. The production gate still needs
the full P1–P8 correspondence, the intended host's measured performance
and device interruption evidence, and independent acceptance of those
results.
