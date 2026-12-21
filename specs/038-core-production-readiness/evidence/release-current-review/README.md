# Reproduce the current Core release evidence

Use an owned Linux x86-64 checkout of this repository. A partial clone
can retrieve the pinned evidence objects from GitHub. Include the
following evidence, baseline and source-review commits when using a
shallow clone.

```sh
git fetch --depth=1 --filter=blob:none origin \
  fdd267a1d19f7be9a6f5e00222e0445624750be0 \
  a3b974056804e9c50daf5265c40e78e4736d4888
git fetch --depth=2 --filter=blob:none origin \
  d6558a2396ec1a6c242a4bf9892ca9659f701bc5
```

Open the pinned Rust shell and make pinned strace available on PATH.
Supply the corrected checkout's compiled release libraries under
`target-release/release/deps`, and the static release libraries under
`source/target/release-build`. Keep the older v0.12.0 Store libraries
from its independently built release target separate. The build receipts
in the linked packets record the required crate bindings. The v0.12.0
and preceding frozen CLI files provide the historical comparisons.
Lean 4.30.0, Lean 4.36.0-rc2 and the locked Z3 binary match the earlier
independent reproduction.

Run the command with a new working directory on owned ext4. The
downloaded candidate package is obtained from the evidence checkout.

```sh
python3 -B review.py \
  --repo /path/to/evidence-checkout --work /path/on/ext4/new-review \
  --candidate-build /path/to/corrected-build --archived-deps /path/to/v012/release/deps \
  --lean /path/to/lean-4.30.0/bin/lean --legacy-lean /path/to/lean-4.36.0-rc2/bin/lean \
  --v012 /path/to/published-v012-behavior --earlier-cli /path/to/earlier-frozen-behavior \
  --solver /path/to/z3 > results.json
```

If the original independent review has just completed in its own
directory, pass that directory as `--reproduced-baseline`. Keep its
result as `baseline.json` and its work under `baseline`. The command
checks the recorded result, restored source and compiler captures
against their published identities before using them.

The command runs the original independent review, package replay,
uniqueness first-failure checks, the shared-ID race, the historical
Store upgrade and the direct 0.4-through-0.8 migration chain. It
reviews the archived compound failure schedules and both full guest
ext4 timing runs. The shared-ID race can choose different winners and
the checker verifies their exact original responses and legal outcomes.

[Candidate build and download](../../release-candidate.md) · [Earlier review](../release-independent-verification/README.md) · [Release acceptance](../../release-acceptance.md)
