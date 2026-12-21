# Reproduce the corrected candidate evidence

This check reads repository objects at evidence commit
`2ce432df181fd37826e669b41a9ca411b937af75`. It restores the corrected
1,687-file candidate into a new checkout and verifies the four release
files supplied by the reviewer against the published manifest and locked
build receipt. It then reruns the archived CLI comparisons, the source
and compiler evidence checks, the Lean replays, and the guest measurement
calculations. It prints each result with the exact source identity.

Use a new directory and a Git repository containing the evidence commit.
A partial clone can fetch the pinned evidence objects from its existing
remote. A populated clone can run the same check offline. The restoration
and package comparison require Python 3.11 or later and Git.

Prepare the four release files in an otherwise empty directory by
following the candidate's locked build instructions. The two older
CLI files are the v0.12.0 executable and the original frozen 0.16.0
candidate executable. The archived replay checker verifies all three
CLI identities and the solver binding. It uses the official Lean
4.36.0-rc2 proof toolchain. The newer scoped packets use Lean 4.30.0. [Lean 4.36.0-rc2 release](https://github.com/leanprover/lean4/releases/tag/v4.36.0-rc2)

~~~sh
python3 -B verify_candidate.py \
  --repo /path/to/evidence-repository \
  --work /path/to/new-audit-directory \
  --dist /path/to/corrected-release-files \
  --lean /path/to/lean-4.30.0/bin/lean \
  --legacy-lean /path/to/lean-4.36.0-rc2/bin/lean \
  --v012 /path/to/behavior-v0.12.0 \
  --earlier-cli /path/to/frozen-earlier-behavior \
  --solver /path/to/pinned-z3
~~~

Compare stdout with `results.json`. The results retain every guest
campaign's recorded verdict. The production gate still needs the full
P1–P8 correspondence, the intended host's measured performance and
device interruption results, and independent acceptance of those results.
