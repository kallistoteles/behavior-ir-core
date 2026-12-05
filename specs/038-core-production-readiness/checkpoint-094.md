# Dependency provenance and compatible tool-build preparation094

**Core is not production ready: 15 tasks complete, 37 open.** Production Native954/quality022, semantics, observations, identities and trust/finality contracts are unchanged. This increment repairs dependency-intake defects and establishes concrete inputs for the pending translator build. It supplies no runtime speedup or new native source theorem.

## Repaired intake

Independent review found that the read-only Nix expression permitted implicit user overlays and inherited Nix settings. It also found that the HTTPS metadata reader followed redirects before checking the final URL, and did not check the URL of an HTTPError response.

The same reviewed test source was run before and after the fixes. The actual red records eight failures and three errors; the green records 12 passing tests. Controller-level cases demonstrate inherited hostile settings, alias retargeting, redirected success/error responses and off-origin error-body acceptance. Other controls cover unchanged tool bytes behind a changed alias, missing aliases, body limits and cumulative limits across requests. HTTPS transport is synthetic; urllib's actual handlers and the actual controller are exercised.

The corrected Nix expression explicitly disables overlays. Its subprocess receives an explicit environment, without inherited loader hooks or Nix configuration; HOME is not reassigned. Both `nix` and the invoked `nix-instantiate` alias are bound to their resolved paths and payloads and checked before execution and afterward. The cache reader rejects redirects before following, checks error origins before reading bodies, and disables inherited proxies.

## Actual observations

Fresh metadata004 closes with worker exit0, unchanged sources, empty process tree/group and no resource stop. Its package metadata is byte-identical to earlier metadata003. The local package set contains OCaml5.4.1, Dune3.21.1 and findlib1.9.8, but Visitors20251010 and no `ppx_deriving_hash` attribute. This is diagnostic package metadata, not a fully authenticated build closure.

Fresh cache-metadata002 also closes0 with unchanged sources and empty tree/group. All three official HTTPS narinfo requests return200, totaling1,946 bytes. The compiler's advertised unpacked size is346,837,040 bytes. No package payload is downloaded, no signature verified, and no compiler installed or adopted.

Twelve complete upstream Git blobs retain their checked Git identities, including the Aeneas root build recipe from093. The pinned Charon source requires Visitors>=20260520 and `ppx_deriving_hash`>=0.1.5. Its own recipes provide both the newer Visitors source and hash plugin0.1.5. Aeneas's pinned Nixpkgs supplies an older Visitors recipe; overriding Charon's package set therefore needs explicit compatibility work. Source inspection does not establish that a candidate builds. Reuse these upstream recipes before inventing replacement tooling.

## Failures and custody

Metadata001 preparation fails at the existing source-link guard; it never becomes a Native run. Its partial setup/source is retained, but no original exception log was saved. A separately labeled fresh control reproduces `NativeAccessorCanarySourceLink`; it is not a reconstructed contemporaneous receipt. Metadata002 closes with worker exit1: Nix's default private reserved-space allocation exceeds the existing1MiB per-file bound and the child receives SIGXFSZ. Metadata003 disables only that private reserved-space allocation, retaining the file/resource limits, and closes0. Its ambient-input gap and cache001's redirect gap remain part of their diagnostic scope; the fresh corrected runs do not retroactively qualify them.

Nineteen already published archives are preserved completely with exact Git-byte comparison, metadata and corruption controls before checkout-copy retirement, relocating957,824 bytes. The closed093 selected export retains all5,738,706 original bytes in a961,675-byte gzip, with a corruption control and original metadata, before raw retirement. Restore its complete original path and metadata before historical093 raw-export consumers. The raw absence changes custody, not the proof's outcome. Protected artifacts remain excluded.

The separate invalid093 export is also retained completely:5,738,706 original bytes in961,675 gzip bytes. Its expected hash is pinned by the published093 assessment. Restore both the selected export and `check/wrong-root-proof.jsonl` before their historical raw consumers. The invalid proof remains rejected; compression does not change its status. The [supplement](evidence/toolchain094-supplement.json) retains the second export's full custody plan, result and controller.

After independent complete packet verification,35 closed supervisor-source copies (449,470 bytes) are retained both in private custody and the public closure archives before raw checkout retirement. Restore their original raw paths and metadata before historical frame verification. Supervisor indices, recorder source contexts, receipts and source-after records remain raw.

## Reviewable evidence and next step

[The assessment](evidence/toolchain094-assessment.json) indexes18 complete files:17 archives with160 source, command, metadata, test, supervisor, retained-failure and custody members, totaling236,412 encoded bytes. Independent review checks every payload and member against its exact source, all five Native closure records and all12 upstream Git identities. Broader orchestration qualification remains incomplete. Phase65 preserves the original clocks and physical/per-run limits. No production task is promoted by these tooling results.

The supplement also preserves publication controls and later custody metadata. Publication reuses the isolated-index and expected-parent lease boundaries with a768KiB combined pack/index allowance. The missing-module red is labeled accurately; ten green helper controls do not qualify the complete publication orchestration. The real user index and active checkout must remain unchanged.

If the closed093 private snapshot index is gzip-preserved after validating the complete new094 seed copy, its restoration ledger is `/var/tmp/behavior-ir-core036-v2/w039/closed-private-index094001/plan.json`. Restore the complete opaque original bytes and metadata before historical093 index consumers. Private index payloads must never be parsed or published; the current094 snapshot stays raw for further publication work.

Next, reserve owned storage for a compatible toolchain, build the pinned Aeneas source with the complete093 generated registry, and run strict actual Rust constructor/default/override translation. No compatibility or correspondence is assumed. Full language/actions, P1–P8, authority/Session, exact observations/identities, durability/recovery/deployment, lifecycle/performance and independent release remain required. The last large-cell endpoint results still miss50/100ms; this increment makes no latency claim.
