# Review the current Core 0.17.0 candidate

The release subject is `955b86227d2c04a648a508381511807786dc9631` with
tree `ff8b5e69251ffc5ff1ff109e066347286261b53f`. This offline command
checks the four release files, the canonical check and rebuild receipts,
and the exact qualification and device kits. It can also review the
saved timing, lifecycle and device captures together.

Keep the following four archives at the relative paths in
[index.json](index.json). They can be used from the evidence checkout
or downloaded individually.

- [Exact distribution](../release-legacy-read-recovery/preview-package.tar.xz)
- [Canonical checks](../release-read-recovery-canonical-check/canonical-check.tar.xz)
- [Qualification kit](../release-read-recovery-deployment/qualification-kit.tar.xz)
- [Device capture kit](../release-read-recovery-device-review/device-capture-kit.tar.xz)

Run with Python 3.11 or later. Set `TMPDIR` to a writable scratch directory
when the system temporary filesystem is constrained. The reviewer keeps
all input archives and saved result directories read-only.

```sh
python3 -B review-release.py > release-review.json
```

Add `--dist /path/to/distribution` to compare a separately built copy of
the four release files. The [package review](reviewed-package.json)
records this check against the repeated canonical build.

Once the intended-host campaigns have produced their saved files, use
the same independently captured host profile for the combined review.
Follow the [qualification instructions](../release-read-recovery-deployment/DEPLOYMENT.md)
and [device instructions](../release-read-recovery-device-review/DEVICE-REVIEW.md).

```sh
python3 -B review-release.py \
  --dist /path/to/distribution \
  --deployment /path/to/resident /path/to/lifecycle /path/to/expected-deployment.json \
  --device-evidence /path/to/device-cases > release-review.json
```

The resident and lifecycle results, expected profile and device cases
retain their original locations or can be copied into separate review
directories. Omit `--device-evidence` to review timing and process
recovery before the device campaign. The command records whether the
five p95 results and physical capture set are ready for independent
deployment review.

Exit 2 means the submitted evidence was verified and the release is on
hold. Exit 1 means evidence verification failed. Complete source
correspondence and independent final acceptance still govern the release
decision. The [regression results](regression.json) confirm the exact
package, reject the earlier package and reject the diagnostic guest
profile for deployment. [Release acceptance](../../release-acceptance.md)
