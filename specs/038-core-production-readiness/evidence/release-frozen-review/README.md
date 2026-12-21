# Review the latest evidence for the frozen Core candidate

This command extends the earlier consolidated review for candidate
`5d4e3c5a577e9419ea7337163afbbe7a9889e3ef`. Use an evidence clone
that has commit `93e69d8a1d5b80799a4a5ae8f8e9f8a26f361c8f`. Allow
Git to retrieve the named evidence blobs if the clone is partial.
Use the exact source checkout and the package from the release download.

```sh
python3 -B review.py \
  --repo /path/to/evidence-checkout \
  --source /path/to/frozen-source --dist /path/to/downloaded-dist \
  --lean /path/to/lean-4.30.0/bin/lean \
  --legacy-lean /path/to/lean-4.36.0-rc2/bin/lean > reproduced.json
diff -u results.json reproduced.json
```

The previous review's manifest and six files are checked against the
same source. Its full native build and earlier execution remain covered
by its own reproduction command. The new review recomputes eight
source-bound packet results. Seven replay their scoped Lean checks in
fresh processes. The reuse and Journal packet rechecks the compiler
excerpts and Journal source bindings. To repeat that packet's full
compiler-dependent kernel run, follow its own archive instructions.

The packaged CLI runs locally from the pinned candidate distribution.
The two deployment reports recompute the existing guest latency and
archived interruption results from their original receipts. A new
latency run and a device interruption must use the intended deployment
environment. The final acceptance record still requires an independent
review of those runs and closure of the complete P1–P8 obligations.

[Earlier consolidated review](../release-current-review/README.md) ·
[Deployment campaign](../../release-candidate.md#run-the-frozen-campaign-on-the-deployment-host) ·
[Device procedure](../../release-journal-publication.md#evidence-from-the-deployment-device) ·
[Release acceptance](../../release-acceptance.md)
