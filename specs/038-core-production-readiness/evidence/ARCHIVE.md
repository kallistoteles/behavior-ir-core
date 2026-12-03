# Closed source-subject archive

The14 subjects listed in cleanup-subject-archive001-manifest.json are retained as deterministic lossless gzip files. Decompress to a separately owned staging location and check the recorded raw byte length/SHA256 before auditing the original receipt's source_subject_ref. The original raw files are also available at Git commit b529897d with their original paths. This changes storage representation only; every receipt and unique source-subject byte remains retained. No proof export, runtime source or protected artifact was removed. The result records performed decompression verification and reclaimed duplicate representation bytes.

Archive002 likewise preserves the closed Session/journal/operation subjects listed in its manifest, with original raw paths at09f5b2fbee53424261d48e9334e88edf14b2a27a. Each decompression was checked before the redundant raw representation was removed.

Receipt archive003 preserves the three older incomplete canonical001/002/003 receipts as verified lossless gzip, with raw Git blobs at61819906. The completed canonical004/010 receipts remain raw. Dedup002 preserves every immutable recorder snapshot path/byte through identical hardlinks; do not modify snapshot aliases in place. See the corresponding manifests and cleanup-evidence-reclamation003-result.json.

Additional closed incomplete canonical005/007 receipts are losslessly compressed with raw hashes and published original commit in cleanup-receipt-archive004-manifest.json. Restore/decompress into owned staging when checking historical raw paths; do not edit retained evidence in place.

Superseded successful canonical010 is also losslessly archived; canonical012 remains directly readable. cleanup-receipt-archive005-manifest.json binds the original published raw receipt and checked gzip. Restore raw historical paths only into owned staging when required.

Closed phase2 recorder dedup004 preserves every snapshot path and byte, sharing 25 further identical snapshots; 1258750 unique apparent bytes reclaimed. See cleanup-recorder-dedup004-manifest.json.

Closed phase2 recorder dedup005 shares 13 further identical snapshots, reclaiming 654550 unique apparent bytes. Baseline canonical004 is losslessly archived as receipt.json.gz (archive006), retaining its exact published raw hash; canonical012 remains the raw current-source result. Restore archived raw paths in owned staging before old consumers that require them. The first archive attempt stopped before archival because an old separate source-after path does not exist; the manifest does not assert that check.

Subject archive003 losslessly compresses 29 further large legacy subjects whose exact published bytes match their closed receipt bindings, reclaiming 5500262 apparent bytes. Current v2 shared native manifests are unchanged. See cleanup-subject-archive003-manifest.json; restore raw subjects in owned staging before historical consumers.

Receipt archive007 losslessly compresses closed published canonical-compile006 and canonical-prepare009 preparation receipts, reclaiming 1231532 apparent bytes. Current full canonical012 remains raw. Exact raw hashes and staging restoration mapping are in cleanup-receipt-archive007-manifest.json.

Evidence archive008 losslessly compresses the published completed opt0 cleanup manifest and closed journal-integrated-validation/operation-recovery-controls receipts, reclaiming 1386282 apparent bytes. See cleanup-evidence-archive008-manifest.json for exact raw identities and restore raw paths in owned staging before historical consumers. Current canonical012 and current proof evidence are unchanged.

Recorder dedup006 shares 27 further closed identical snapshots, reclaiming 1359450 unique apparent bytes; all paths/bytes remain. See cleanup-recorder-dedup006-manifest.json.

The incomplete quota-stopped typing-shape-retain001 output was relocated byte-for-byte to private owned preserve-partial-retention001 storage (required evidence, not a disposable compiled cache), reclaiming 2247001 artifact bytes. Failed receipt and exact per-file hashes/backup paths remain in cleanup-partial-retention001-manifest.json. Original source/proof inputs are unchanged.

Recorder dedup007 shares the two closed retain001/002 snapshots, retaining their paths/bytes and reclaiming 100700 unique apparent bytes. See cleanup-recorder-dedup007-manifest.json.

The three historical shared source inventories in `cleanup-source-inventories009-manifest.json` are losslessly gzip-archived. Restore their exact original filenames/bytes in owned staging for historical consumers. The current97eb inventory remains raw.

Four complete historical receipts in `cleanup-evidence-archive010-manifest.json` are losslessly gzip-archived. Decode them to their original names in owned staging for historical consumers. Current canonical012 and typing-model005 receipts remain raw.

The exact `typing-candidate-extract009/receipt.json` was restored from its verified gzip archive for current typing-chain validation. Both preserved representations remain; other archive010 receipts require staging restoration.

Four complete original gzip replay files are packed byte-for-byte in `complete-original-replays-011.tar.xz`; `cleanup-replay-archive011-manifest.json` maps members to original names/hashes. Extract into owned staging before historical consumers; then apply the original gzip decoding. No proof terms were dropped or re-encoded.

Seven older typing extraction receipts001–007 are gzip-archived byte-for-byte; see `cleanup-evidence-archive012-manifest.json`. Restore original names in owned staging for historical consumers. Current extraction009 and actual-source controls010 onward remain raw.

Two complete46-root proof-result JSON documents are losslessly gzip-archived; see `cleanup-proof-results-archive013-manifest.json`. Restore their original names in owned staging when reproducing historical evidence.

The closed historical receipts in `cleanup-historical-receipts014-manifest.json` are losslessly gzip-archived, including their original failure/success status. Restore original filenames in owned staging for historical consumers. Current typing/extraction producers and canonical012 remain raw.

Additional closed historical runtime/model/control receipts are losslessly gzip-archived with all original statuses; see `cleanup-historical-receipts017-manifest.json`. Restore original names in owned staging for historical consumers. Current typing producers and canonical012 remain raw.

Historical shape/identity proof receipts are losslessly gzip-archived; see `cleanup-typing-receipts018-manifest.json`. Failed/quota statuses are preserved. Restore original names in owned staging for historical consumers. Current reuse anchor shape002, typing producers and representation receipts remain raw.

Closed recorder dedup026 shares 47 further identical owned recorder snapshots; all paths/bytes/modes remain. Never modify aliases in place. Receipt archive027 preserves unsuccessful canonical013 (time cap) and canonical014 (three actual-header/error-order regressions) byte-for-byte as gzip. Restore exact original names/hashes in owned staging when needed. Current accepted canonical012 remains raw. Both attempts retain their original failure statuses.

Recorder dedup028 preserves eight further closed snapshot paths/bytes as identical owned hardlinks. Receipt archive029 preserves the complete unsuccessful time-limit attempts canonical015/016 as verified gzip; original statuses remain. Restore exact raw names/hashes into owned staging for historical consumers. Current successful canonical017 and prior canonical012 remain raw.

Cleanup087 shares further closed identical recorder snapshots and losslessly gzip-archives the historical receipts/failed-version source inventories listed in cleanup089-manifest.json. Every original byte, mode and status is preserved; private raw backups are bound. Restore exact original filenames/bytes (or decode into owned staging) before historical consumers expecting raw paths. Current candidate and protected raw proof/canonical anchors remain unchanged. Never modify hardlink aliases in place.

Recovery pilot manifest compaction090: recovery-pilots-001/manifest.json is retained as standard manifest.json.gz, with exact original identity/mode in cleanup090-manifest.json and a private exact backup. Restore the original raw path/mode before using the original retention controller; inputs.tar.xz and its complete member inventory are unchanged.

Recovery pilot manifest compaction091: invocation-pilots-001/manifest.json is retained as standard manifest.json.gz, with exact original identity/mode in cleanup091-manifest.json and a private exact backup. Restore the original raw path/mode before using the original retention controller; inputs.tar.xz and its complete member inventory are unchanged.

Sharing092 preserves identical monitor bytes, paths, modes and ownership for qualified closed runs as hardlinks. Exact qualifications are in cleanup092-manifest.json; no decoding or semantic status change is involved.

Sharing093 preserves identical monitor bytes, paths, modes and ownership for qualified closed runs as hardlinks. Exact qualifications are in cleanup093-manifest.json; no decoding or semantic status change is involved.

Cleanup094 losslessly archives the closed historical canonical026 receipt and failed migration source inventories listed in cleanup094-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.

Cleanup095 losslessly archives the closed historical canonical027 and workspace-preparation receipts listed in cleanup095-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.

Sharing096 preserves identical monitor bytes, paths, modes and ownership for qualified closed runs as hardlinks. Exact qualifications are in cleanup096-manifest.json; no decoding or semantic status change is involved.

Cleanup097 losslessly archives the closed superseded green native input inventories listed in cleanup097-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.

Sharing098 preserves identical monitor bytes, paths, modes and ownership for qualified closed runs as hardlinks. Exact qualifications are in cleanup098-manifest.json; no decoding or semantic status change is involved.

Cleanup099 losslessly archives the closed closed failed native input inventory listed in cleanup099-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.

Cleanup100 losslessly archives the closed closed failed native input inventory listed in cleanup100-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.

Sharing101 preserves identical monitor bytes, paths, modes and ownership for qualified closed runs as hardlinks. Exact qualifications are in cleanup101-manifest.json; no decoding or semantic status change is involved.

Cleanup102 losslessly archives the closed closed historical receipt and superseded green native input inventory listed in cleanup102-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.

Cleanup103 losslessly archives the closed superseded green native input inventory listed in cleanup103-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.

Cleanup105 losslessly archives the closed qualified closed historical native preparation/scoped receipts listed in cleanup105-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.

Sharing106 preserves identical monitor bytes, paths, modes and ownership for qualified closed runs as hardlinks. Exact qualifications are in cleanup106-manifest.json; no decoding or semantic status change is involved.

Sharing107 preserves identical monitor bytes, paths, modes and ownership for qualified closed runs as hardlinks. Exact qualifications are in cleanup107-manifest.json; no decoding or semantic status change is involved.

Cleanup108 losslessly archives the closed closed workspace preparation receipt listed in cleanup108-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.

Sharing109 preserves identical monitor bytes, paths, modes and ownership for qualified closed runs as hardlinks. Exact qualifications are in cleanup109-manifest.json; no decoding or semantic status change is involved.

Cleanup110 losslessly archives the closed closed consumer preparation receipt listed in cleanup110-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.

Cleanup111 losslessly archives the closed qualified closed historical native receipts listed in cleanup111-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.

Sharing112 preserves identical monitor bytes, paths, modes and ownership for qualified closed runs as hardlinks. Exact qualifications are in cleanup112-manifest.json; no decoding or semantic status change is involved.

Cleanup113 losslessly retains the superseded canonical027/028 native inventories as standard gzip. Exact original bytes/modes, closure/source qualifications and private backups are in cleanup113-manifest.json. Restore exact raw paths/modes before historical raw-only readers. Current canonical029 input inventory and all protected proof anchors remain raw.

Cleanup114 reclaims only the closed raw tmp/endpoint-endpoint031-n256-h8 output copy after all422 files and modes match invocation-pilots-001/inputs.tar.xz and its published manifest. All bytes, unique timings and results remain in that unchanged standard archive; source/binary/project summaries remain. cleanup114-manifest.json gives original directory/file modes, archive-member mapping and exact restore instructions. Restore the original root before historical raw-only consumers. No current source, active benchmark, protected parameters or unique failed MIR is touched.

Cleanup115 reclaims only the closed raw endpoint036base and endpoint036once n256/h8 output copies after all844 files and modes match publication-check-pilot-001/inputs.tar.xz and its published manifest. All bytes, unique timings and results remain in that unchanged standard archive; source/binary/project summaries remain. cleanup115-manifest.json gives original directory/file modes, archive-member mapping and exact restore instructions. Restore the original root before historical raw-only consumers. No current source, active benchmark, protected parameters or unique failed MIR is touched.

Sharing116 preserves identical monitor bytes, paths, modes and ownership for qualified closed runs as hardlinks. Exact qualifications are in cleanup116-manifest.json; no decoding or semantic status change is involved.

Cleanup117 reclaims only the closed raw endpoint037base and endpoint037memo n256/h8 output copies after all844 files and modes match constructed-history-pilot-001/inputs.tar.xz and its published manifest. All bytes, unique timings and results remain in that unchanged standard archive; source/binary/project summaries remain. cleanup117-manifest.json gives original directory/file modes, archive-member mapping and exact restore instructions. Restore the original root before historical raw-only consumers. No current source, active benchmark, protected parameters or unique failed MIR is touched.

Sharing118 preserves identical monitor bytes, paths, modes and ownership for qualified closed runs as hardlinks. Exact qualifications are in cleanup118-manifest.json; no decoding or semantic status change is involved.

Sharing119 preserves three closed identical reference-checker executables as one inode. Qualification precedes replacement in cleanup119-plan.json; cleanup119-manifest.json records the result. Proof exports, logs, source and the partial quota-failed executable remain intact.

Sharing120 preserves five additional complete closed reference/relational checker copies as hardlinks to the qualified canonical checker. Each cleanup120-CASE-plan.json is written before replacement; its paired manifest records the allocated bytes reclaimed. All logical paths, bytes, modes and ownership remain. The relational-model-pilot-001 standard archive retains full project/source/proof products and their exact path/mode mappings; compiled products remain private and the historical partial quota-failed binary is untouched.

Cleanup126 archives and verifies four complete closed Rust library cache files before reclaiming their single-link copies. cleanup126-rlibs/manifest.json records every original byte/hash/path/mode/owner and restoration instruction; result.json records reclamation. Normal source/applications/benchmark are rechecked before/after. Restore before old raw-library consumers. Protected parameters, SDK and unique failed MIR remain untouched.

Cleanup132 verifies the complete published041/042/043 archives before reclaiming twelve closed raw proof-cache paths. Restore every exact member/path/mode/owner from cleanup132-plan.json before a historical raw-path consumer. Full valid and deliberately invalid proof terms, source identities and original outcomes remain unchanged in the standard archives.

Cleanup133 verifies the complete published019 archive before reclaiming four closed raw proof-cache paths. Restore every exact member/path/mode/owner from cleanup133-plan.json before a historical raw-path consumer. Full valid and deliberately invalid proof terms, source identities and original outcomes remain unchanged in the standard archives.

Cleanup135 verifies the complete published016–018 archives before reclaiming selected closed raw proof-cache paths. Restore every exact member/path/mode/owner from cleanup135-plan.json before a historical raw-path consumer. Full valid and deliberately invalid proof terms, source identities and original outcomes remain unchanged in the standard archives.

Cleanup143 verifies the original published044/043 manifests and every complete archive payload before lossless manifest gzip. Restore exact raw manifest paths from cleanup143-manifest-restoration.json before any historical raw-path consumer. The original JSON bytes, archive payloads, identities and outcomes remain unchanged and accessible in their original Git commits and standard gzip.

## Read checkpoint restoration (cleanup149)

`cleanup149-plan.json` records eight exact published index paths now stored as standard lossless gzip. Restore the complete original bytes, SHA, mode and current owner before any historical raw-index consumer. This includes the transition/reference/relational, constructed-history and publication-check manifests and the three historical native source inventories for quality012–014. Archive payloads, current quality015 inputs and original outcomes are unchanged.

The first read retention run crossed the artifact cap after writing complete output. It remains failed. Its full archive, draft manifest and result index are preserved under the exact private paths in the ledger. Proof001 remains a failed cache-limited attempt; its complete original raw proof export has been restored from the existing lossless gzip and shares equal checked transport bytes. Future retention keeps those original raw bytes and excludes only their derived gzip wrapper, which remains private.

## Migration checkpoint restoration (cleanup150–159)

Cleanup150 retains35 closed historical source-input indexes as standard gzip after matching their complete bytes to published Git44f6bb3. Its plan/manifest give original paths, hashes, modes and ownership. Restore exact raw files before historical consumers; current quality015 inventory remains raw. Cleanup151 verifies the complete published046 archive before removing six raw read proof paths; its plan/manifest give every exact archive member and restoration path. No proof term or original outcome is lost.

Cleanup152/153/154/156/157/159 and cleanup146-migration001 share only complete byte-identical qualified closed modules, checkers or proof transports; paths, modes, ownership and original failed statuses are retained. The killed quota attempts remain failures. Cleanup139-migration001 similarly shares complete identical recorder sources. No compiled product substitutes for a fresh proof check.

Cleanup155 preserves the entire82,989,429-byte partial quota-failed checker as standard gzip at the exact private path recorded in cleanup155-plan.json. The compressed28,664,996-byte payload is outside the publication archive; its complete compressed/uncompressed hashes, ownership, mode and original path are recorded. Stream-decompress and verify all original bytes before restoring that path for a historical consumer. It is an incomplete executable and carries no proof authority. The one explicitly registered compiled-binary streaming operation does not increase the ordinary32MiB data limit. Native source/apps, protected parameter artifacts, unique MIR and SDK are untouched.

## Single-entity migration restoration (cleanup160)

Cleanup160 verifies every complete044/046/047 archive payload before losslessly gzipping the two published046/047 manifests and reclaiming16 archived raw proof-transport paths from044/047. The exact source commit, original bytes/SHA/mode/current owner and gzip/tar member mappings are in cleanup160-plan.json. Restore the complete original paths before ANY historical raw-path consumer. Published archive payloads, proof terms and original failed statuses are unchanged. Current quality015 inventory, native applications, SDK, unique MIR and protected parameter artifacts are untouched.

The named-controller cache qualifiers now also recognize single_migration_gate.py and its exact owned project group; the complete old/new helpers are retained in single-cache-qualifiers-source-001. Previous helper versions remain in published047. New cleanup152/153 ledgers preserve complete byte/mode/owner-identical modules/checkers only after individual source/process closure; cleanup139-single001 shares identical recorder snapshots. All source versions and original outcomes remain.

Cleanup162 preserves the complete1,980,208-byte quota-failed first single-migration retention archive at its original private stage path, with full draft manifest/result indexes in failed-output. It remains an ArtifactGrowthLimit failure despite exit0. Four strictly successful closed historical canonical012/017/018/023 receipts are standard lossless gzip; exact original Git bytes, hashes, modes, current owners and restoration paths are in cleanup162-plan.json. Restore them before historical raw-receipt consumers. Current canonical034/quality015 remain raw. The second retention separately qualifies the failed attempt and preserves its complete original bytes without treating it as success.

## Local follow-up049 preservation (publication pending)

receipt-preservation-native049001-plan.json losslessly preserves canonical029–032 raw receipts as standard gzip; receipt-preservation-native049002-plan.json does the same for canonical021. All original raw bytes match published commit12df6d8a8fca1400328574edc6a1d78fd95919c1. Restore exact raw paths, bytes/SHA/modes/current owner before their historical consumers. Canonical034 remains raw.

published-transport-reclaim-native049001-plan.json and its manifest bind the complete published048 archive, all576 payloads, the lossless manifest.json.gz and four archived raw proof exports. Restore the exact048 raw manifest and export paths before old consumers. The standard inputs.tar.xz remains unchanged. No historical outcome is promoted and no protected artifact is accessed.

cleanup153-native-primitive-* plans record complete byte-identical universal executable sharing from closed jobs; native weak1 retains its CacheGrowthLimit failure. cleanup139-native049001/002/003 plans preserve identical closed recorder snapshots at their original paths. These are storage operations only, with unchanged original evidence bytes and no proof acceptance.

Failure-receipt-preservation-native049001-plan.json losslessly preserves closed published canonical020/033 WallLimit receipts as standard gzip. Complete private original copies and prepared gzip precede replacements; all bytes match published12df6d8a8fca1400328574edc6a1d78fd95919c1. Restore exact raw paths/bytes/SHA/modes/current owner before their consumers. The original exit−9/WallLimit and leftover flags remain failures. Canonical034/036 stay raw. This is storage preservation only, with no gate acceptance.

Failure-receipt-preservation-native049002-plan.json losslessly preserves closed current-source canonical035/036 WallLimit receipts with complete private originals and standard gzip. Raw identities are fixed in the policy and full roundtrips preserve every original byte, mode and failure/leftover flag. Restore exact raw paths/bytes/SHA/modes/current owner before their consumers. Canonical034 and successful037 stay raw. No retrospective acceptance is inferred from037. Cleanup139-native049006 preserves one more identical closed recorder snapshot at its original path.

## Actual primitive package049

Native-primitive-pilot-001/manifest.json.gz is standard bounded gzip JSON; inputs.tar.xz is standard tar/xz with32MiB dictionary. It maps1265 paths to833 complete payloads in2845196 archive bytes, SHA25662d76658e84370832b517ded46c86cdcd73d93c7696a7f4611176fe2679be4ed. Logical raw035/036 aliases use the exact complete private before copies, so restoration recovers the original raw paths. All subject/import tables remain complete payloads; the index refers to them without repeating them.

Compiled backend caches are pinned external inputs. Their complete3600-file identity catalog and277 Lean/build sources are retained with all selected transitive literal good/invalid proof exports. Native/analysis tools and SDK remain pinned external dependencies.

Native-primitive-cache-reclaim001 records the closed rejected oversized reproducible cache bundle removal without reading beyond the ordinary32MiB limit. Native-primitive-publication-reclaim001/002 preserve rejected002/003 publication bytes completely in the verified private archives/manifests before removing the copies. All three retention failures stay failed.

Native-primitive-manifest-preservation001-plan.json records ten obsolete published content-addressed source manifests as full standard gzip. Raw hashes match published12df6d8a8fca1400328574edc6a1d78fd95919c1; restore each exact raw path/bytes/SHA/mode/current owner before its consumer. Current015/016 and actual primitive/current canonical manifests are untouched. The initial postcheck's already archived noncurrent keeper assumption and exact finalization controller/source frames are retained.

Checkpoint050 retains the complete endpoint-locality-pilot-001 standard tar/xz archive and compressed manifest (213 path mappings,147 payloads). Both normal/profile executables, projects, complete originals/restarts, full timing-only source frames and controls are retained. Unchanged native source is bound to the published1cd11e79 tree and exact source table.

endpoint-diagnosis-preservation002-plan.json losslessly replaces eleven explicit published raw records with standard gzip; full private before copies remain. endpoint-manifest-preservation003-plan.json and004-plan.json similarly preserve twelve obsolete published content-addressed source tables. Restore each exact raw path from its gzip with recorded byte count/SHA/mode/current owner before historical raw-only consumers. These mappings include cleanup114/115/117 ledgers and selected old proof stdout/receipt paths. All original outcomes, including failures, remain unchanged. Current quality015/016 and the new instrumentation source table stay raw. Total evidence bytes reclaimed:5402485.

endpoint-release-cache-preservation001-plan.json maps four exact closed single-link release-library cache files to complete standard gzip in the private owned endpoint-release-cache-preservation001 directory. Every byte is roundtrip-verified before raw unlink. Restore exact bytes/SHA/path/mode/owner before old raw-library consumers; Cargo may otherwise rebuild from retained source/locked tools. Cache bytes reclaimed:44763566. Current QA libraries, normal applications, all source/proof exports, SDKs, protected parameters and unique failed MIR are unchanged.

The initial endpoint preservation preparation failed on an already existing equivalent gzip before any replacement loop; its original controller and prepared full before copies remain private, with before/after controller frame and failure explanation in endpoint-diagnosis-preservation-source001. Both initial archive publication attempts refused headroom before publication began; their records remain endpoint-locality-publication-attempt001/002.json. The final archive publishes only after lossless preservation frees the required space under unchanged caps.

Value051 preservation005 losslessly compresses four explicit obsolete published native source tables, reclaiming716,371 evidence bytes. Current quality015/016 and candidate051 tables stay raw. Full Git equality, complete standard-gzip roundtrip, private original copies, modes and exact restoration mappings are recorded in [the plan](endpoint-manifest-preservation005-plan.json). Restore original raw paths before historical raw-only consumers; no acceptance follows.

Value051 preservation002 losslessly preserves126 explicit published closed record transports as standard gzip, reclaiming2,400,957 evidence bytes. Complete Git-c112 equality, strict historical closure, private full originals, roundtrips, modes and original raw-path restoration mappings are recorded in [the plan](published-record-preservation-value051002-plan.json). Current canonical/native-quality/baseline-build/probe records remain raw. Restore exact raw paths before historical raw-only consumers; no acceptance follows.

Value051 preservation003 losslessly preserves180 additional obsolete published closed record transports as standard gzip, reclaiming2,442,997bytes after the verified package failed its unchanged-cap publication preflight. Every packed/current entry and baseline build is excluded. Historical successful canonical transports are eligible; latest canonical041 stays raw. Complete Git-c112 equality, strict historical closure (including bounded gzip receipt reading), full private originals, modes and exact restoration mappings are recorded in [the plan](published-record-preservation-value051003-plan.json). Restore original raw paths before historical raw-only consumers.

Value051 cache preservation003 retains complete standard-gzip copies of two closed reproducible QA libraries, freeing23,611,250bytes; [its plan](cache-library-preservation-value051003-plan.json) and input policy additionally record original mtime/atime for cache-sensitive restoration. Runtime binaries, current probe3c842, sources and SDKs are excluded.

[Value051 package](value-normalization-pilot-001/manifest.json.gz) retains706 original paths/635 complete payloads in a3,560,048-byte standard tar/xz, SHA2564a134f58514e4e4d57fa223958d952300187d5d5e09ceaa2ee3137e38f1d264c. Fifteen baseline imports explicitly refer to complete verified members in published050. Baseline root files additionally retain their complete preserved standard tar/xz and original-path/mode/directory manifest. Candidate root originals, timings, restarts, actual source/float-control frames and current validation controls are complete package entries. No whole-product/source-to-binary acceptance follows.


## Evaluation/admission boundary052

`evaluation-typing-pilot-001/inputs.tar.xz` and its standard gzip JSON manifest retain10,791 complete copied-source/proof/control/native-input/output files, including all2,560 CLI requests and full responses and the failed smoke/quota attempts. Archive bytes8007452, SHA256106344e807e673584bf00684127154d65640b470306e8b70c212a26c2e00306a. Each member is verified with bounded complete decoding; omission/corruption controls reject. Reproducible compiled caches are excluded; no unique private raw evidence is removed.

Library preservation eval052001/002 retains complete standard gzip files under the corresponding private `cache-library-preservation-eval052001`/`eval052002` roots, with exact original paths and restore metadata in the public plan/manifest records. Test-executable preservation eval052001/002/003 similarly retains90 closed tracked integration-test executable caches under private `test-executable-preservation-eval052001`/`eval052002`/`eval052003`; complete standard gzip, hashes, modes/owner/timestamps and original paths are recorded before each unlink. Main CLI/consumer/endpoint applications, libraries/probes, sources/proofs/SDKs and protected paths are excluded from those test batches.

Checker preservation eval052001 retains three closed proof/benign/wrong-root checker executables under private `checker-preservation-eval052001`; its public plan/result records complete raw/gzip hashes, paths and metadata. All compressed originals were synced and roundtrip-verified before reclamation. Restore exact bytes/mode/ownership/mtime/atime at original cache paths before historical cache-sensitive consumers. No failed quota run is converted to proof acceptance; axiom001 explicitly retains `leftovers_killed: true`, followed by empty tree/group, while the independent axiom002 retry supplies the actual rejection.


## Type-resolution stage053

`type-resolution-pilot-001/inputs.tar.xz` and its standard gzip JSON manifest retain2,455 complete copied-source/proof/control/CLI files, including all460 actual requests/full outputs and the initial failed smoke proof. Archive bytes384772, SHA2568c79cd2a0b5115fb6dc0ef9441041ad3806269a5769907e3d680011330f1cfa7. Every member is bounded/roundtrip checked; omission/corruption controls reject. Reproducible compiled caches are excluded, and no unique raw private evidence is deleted.

Test-executable preservation eval053001/002 retains80 additional closed tracked integration-test caches in private `test-executable-preservation-eval053001`/`eval053002`, reclaiming252585306/120127000 net bytes only after complete standard gzip sync and roundtrip verification. Public plans/results bind original paths, hashes, modes/owner/timestamps and complete private compressed copies. Restore exact bytes and metadata before historical cache-sensitive consumers; current CLI/consumer/endpoint applications, libraries/probes, sources/proofs/SDKs and protected artifacts are excluded.


## Declaration validation054

`declaration-validation-pilot-003/inputs.tar.xz` and its standard gzip JSON manifest retain5,654 complete source/proof/control/CLI files, including all1,235 requests/full outputs and the initial failed smoke. Archive bytes1107328, SHA256a0610fe647c959a75e8b4422c6b9f8018889e7531215e6ff9782a1c506baa4a5. Every member is bounded/roundtrip checked; omission/corruption controls reject. Reproducible compiled caches are excluded; unique raw source/proof/CLI evidence remains.

`checker-dedup-eval054001-plan.json`/result qualify five terminal owned identical checker executables. All raw paths, bytes, modes and ownership remain as immutable hardlinks;479114144 unique apparent bytes are reclaimed. Two historical quota failures qualify only for closed cache preservation, never proof acceptance. Restore independent complete copies from the recorded anchor and per-path timestamps before consumers requiring mutation or original timestamps. No source/proof export/current application/SDK/protected artifact is changed.

Failed retention001 (DataFreeFloor) and002 (ArtifactGrowthLimit) retain every original package-file byte under private `declaration-validation-failed-retention001`/`002`, with complete hashes, modes/owner/timestamps and original paths in their public preservation ledgers. Restore those exact bytes/metadata before historical raw-only consumers; no failed package is accepted. Source002/003 frames record separate package names and the performed switch to standard xz preset8. Public package003 is the completed verified result.


## Checkpoint057 registry evidence and lossless storage preservation

`registry-construction-pilot-001/manifest.json.gz` indexes every complete member of `registry-construction-pilot-001/inputs.tar.xz` (1,960 files;1,123,036 bytes; SHA256 a6e6be1d86a32bf2d343ccb1afe99bb9f723039da3ba8f4c57d51e83e4a01e2f). Source/proof/native/failed/control bytes remain; reproducible compiled caches are excluded. Both member omission and corruption reject. Private raw subjects remain under ownedw039.

`registry-manifest-preservation057001-plan.json` maps six obsolete source-input tables to complete standard `.json.gz` files with original byte count/SHA/mode. `registry-ledger-preservation057001-plan.json` similarly maps five obsolete published cleanup ledgers. Restore the exact raw paths, verify those identities and apply the recorded modes before historical raw-only consumers. Complete private before copies remain in the corresponding ownedw039 preservation directories. Current native-quality015/016/017 source tables remain raw.

`cache-library-preservation-registry057001-plan.json` and `...057002-plan.json` map individually qualified closed owned library/metadata cache paths to complete standard gzip restoration files under ownedw039. Restore exact bytes/mode/ownership/timestamps before consumers of those original paths. The failed002 preparation made no cache mutation and is separately retained. Protected QA/probe library inputs are excluded.

`registry057-compiled001` through `registry057-compiled008` and `registry057-recorder001`/`002` plans/results retain immutable byte-identical sharing mappings and original metadata. All raw paths and bytes remain. Restore independent copies and recorded per-path times before a historical consumer needing mutation or original timestamps. Cache-limited subject qualification is only for preservation, never proof acceptance. No protected parameter artifact is accessed or removed, and no evidence failure is promoted.


## Checkpoint058 command classifier preservation

`command-scalar-pilot-001/manifest.json.gz` indexes every complete member of `command-scalar-pilot-001/inputs.tar.xz`:3,699 files,2,479,052 bytes, SHA256 1050ee16e300179f27d8649488ada638c7bc91bd8814ebf7428103933cc7766d. Both full1,630-file source variants, complete extraction/generated/external-template/model/proof/invalid-proof/checker-C/native-request/output/failed subjects remain. Reproducible compiled applications/probes/smokes and locked compiled imports are excluded; private raw subjects and private probe remain. The unchanged backend's complete source/build archive and identity catalogue are referenced through049/055; no old application proof acceptance is inherited. A private complete archive was validated before publication, and omission/corruption controls reject.

`command-ledger-preservation058001-plan.json`, `...058002-plan.json`, `command-cost-preservation058001-plan.json` and `command-history-preservation058001-plan.json` map7+31+7+18 published raw records to complete standard gzip files, retaining original bytes/SHA/mode and private before copies. Restore exact raw paths and verify those identities before historical raw-only consumers, including old performance/cleanup derivations. The latter plan preserves canonical038/039/040 receipt failures with their exact WallLimit/assertion statuses; closure permits preservation only, never acceptance. Current native-quality015/016/017 source tables and canonical041 validation inputs remain raw.

`command-cache-alias-preservation058001-plan.json` maps two complete owned build-library alias groups to standard gzip restoration files under ownedw039. Restore every exact alias with recorded byte count/SHA/mode/owner/timestamps and original hardlink relationship before historical cache consumers. `command-test-cache-preservation-command058001-plan.json`/`...058002-plan.json` retain complete bytes and restoration metadata for6+20 qualified closed reproducible test executables. Current CLI/consumer executables and protected QA/probe library inputs are excluded. Test binaries can also be rebuilt from locked inputs.

`command058-compiled001` through `003` and `command058-recorder001`/`002` plans/results retain byte-identical immutable sharing mappings and original metadata. All raw shared paths/bytes remain; restore independent copies and recorded per-path times before mutation-sensitive or timestamp-sensitive consumers. The cache-limited proof001 exits0 but retains CacheGrowthLimit and is never accepted. Compiler/cache preservation grants no proof authority.

The mutable standalone `target/debug/libbehavior_core.rlib` is now the labelled private Entity/Exact Rust mutant (SHA256 43aa674fb5812baabe110529ed6fedd36f3a199b9b2da38d2e57c2ec89a3d6b1), not a current normal-source library attestation. Pin/build the exact intended source for any later library probe. The validated CLI and consumer binaries remain byte-identical to native quality017.


## Published055 archive worktree duplicate

`wire-primitive-pilot-001/archive-reference.json` records its unchanged1,570,172-byte standard archive, SHA256 7bfd1bfae68f2b1d90910ff3f5b848f54ee7af744e1c3047088317d5c8b7ef32, reachable published commit f09cd1018a9d7e7c06f5f8f3587fdc67f2590b94 and exact Git blob96f234521324bb078a562cc5861e3c9ec8dcb721. A complete private mirror under ownedw039 was fsynced and byte-checked against the original, its retained manifest and the published Git object before removing the duplicate worktree body. [The archive directory README](wire-primitive-pilot-001/README.md) links directly to the published body. Restore the exact original path from that blob or mirror, verify bytes/SHA and restore recorded metadata before historical raw-only consumers. Current058 archive and validation inputs remain available at their original paths; supervised command-storage-final-check001 rechecks complete current result/package/native quality after preservation and closes0 with unchanged source, empty process tree/group and no leftover kill. This is storage preservation, never new proof acceptance.


## Checkpoint059 command construction and storage

`command-construction-pilot-001/inputs.tar.xz` and its standard gzip JSON manifest retain1,994 complete copied/generated/model/proof/control/native-request/output members in6,480,024 bytes, SHA256 `2acf7b14176ca73fd28621eb84720c8d23820fb94a329e0ca4763a3c4c2d77db`. Every member is checked, and omission/corruption controls reject. Complete original raw proof exports are losslessly rehydrated inside the tar from preserved standard gzip; manifest storage rows bind the gzip source identities and restoration plans. The initial21,618,068-byte private archive also passed integrity checks but was not published because its double-compressed representation was too large. Its unchanged package/manifest remain private, and `command-retention-source001` retains the exact controller change.

`command-failed-export-preservation059001-plan.json` retains two complete failed002 exports in standard gzip, reclaiming44,730,451 bytes. `command-proof-export-preservation059002-plan.json` preserves seven further full exports, reclaiming71,096,246 bytes. Before a historical raw-only consumer, restore each recorded original path, bounded complete bytes/SHA, ownership/mode and timestamps. All proof terms remain; cache-stopped outcomes retain their failed status. Compiled001–010 share only closed byte-identical compiler artifacts, keeping every raw path/byte and metadata restoration ledger. `command059-recorder001` shares15 identical closed recorder sources. Test-cache preservation command059001/002/003 retains57 complete test executables in standard gzip; the current CLI/consumer and protected QA/probe caches are untouched. Cache-preparation, missing historical anchor and ownership-policy rejections remain explicitly recorded.

The duplicate worktree archive bodies for entity056, registry057, evaluation052, expression043, operation044 and command058 are replaced by `archive-reference.json` in their original directories. Each reference binds exact reachable published commit `ace1977264f82adda0ee6f7b135ece7e47d56816`, Git blob, full private mirror, original mode/owner/timestamps and restoration command. All full original manifests remain. Each directory README links to its unchanged published archive body. Restore that exact original body and metadata before historical raw-only consumers. `command-construction-final001` checks all six references against both Git and private mirrors and the complete original manifests. Storage preservation never grants proof or release acceptance.

Current059 final checking rederives both31-root proof subjects, eight semantic/two audit controls and all56 complete native comparisons; checks every public archive member and retention controls; and rechecks native quality017 against all1,630 current native inputs and actual CLI/consumer identities. It closes0 with unchanged source, empty process tree/group and no leftover kill. Phase35 preserves all original clocks and other per-run/resource bounds. Protected historical parameter artifacts, unrelated PID2217256 and the excluded oversized MIR are untouched.


## Continuation060 development and preserved059 body

`admitted-schema-development-pilot-001` retains30 complete copied source/controller/subject/command/log members from all five development attempts. The first four fail proof-script elaboration; the fifth compiles. This standard tar/xz package and complete gzip JSON manifest are member-roundtrip checked, exclude only reproducible .olean files and grant no fresh proof acceptance. Development source/result hashes and all closed outcomes are bound in `admitted-schema-development-001.json`.

The duplicate059 archive worktree body is replaced by `command-construction-pilot-001/archive-reference.json`, binding published commit0ea4815c485a2d43bbaa5b74cd27b1dae1950718, Git blobf0dc4e183c54e7e3cad7ea38b5e369bdcd9edd0a,6,480,024 bytes and SHA2562acf7b14176ca73fd28621eb84720c8d23820fb94a329e0ca4763a3c4c2d77db. A complete private mirror is fsynced and byte-checked before duplicate removal; the original manifest remains. The archive README and current059 report link to its exact published body. Restore exact raw path/bytes/mode/ownership/timestamps before historical raw-only consumers. `admitted-schema-storage-check001` closes0 after checking full Git/mirror equality, all1,994 members, omission/corruption controls and current Native quality017; source is unchanged and process tree/group empty. No old proof or product acceptance is inherited. All original resource caps/clocks remain.


## Checkpoint060 final admitted schema composition

`admitted-schema-pilot-001` retains1,023 complete members in a2,625,560-byte standard tar/xz, SHA256 `6af0ac0f4d40f160e73b9da11ba9fee8d416101da6e0febf30861482acdd3fd3`, with a complete standard gzip JSON manifest. Complete source projects, good/invalid proof exports, checker Lean/C source, commands, controls, diagnostics and all nine development versions remain. Compressed exports are losslessly rehydrated to original raw tar paths, with exact gzip/raw identities and restoration-plan mappings. Omission/corruption controls reject. No Aeneas application or earlier application proof acceptance is inherited.

`schema-proof-export-preservation060001/002/004-plan.json` preserve closed accepted057/059/056/052 and060 baseline exports in complete standard gzip; `schema-failed-export-preservation060003-plan.json` preserves every byte of the cache-stopped002 export files. Restore each exact raw path, full byte count/SHA, ownership/mode and recorded timestamps before historical raw-only consumers. These are storage representation changes, not new proof acceptance; CacheGrowthLimit remains failure. Compiled001–005 share only closed byte-identical compiler artifacts, preserving every raw path/byte and metadata restoration ledger. Recorder001 shares24 identical closed recorder sources. No protected historical parameter artifact, unrelated PID or excluded oversized MIR is accessed.

Duplicate worktree archive bodies for declaration054 and resolution053 now have complete Git/private-mirror restoration references, original manifests and linked READMEs. Their published commit isb130c034d6ba4c4a1f5accef27f21fd7bb925799; exact blob/bytes/SHA/metadata and restore commands are in each reference. Complete private mirrors are fsynced and byte-checked before duplicate removal. Restore the exact raw bodies before historical raw-only consumers. Current060 final checking verifies these references and the preserved059 body, rederives both21-root subjects and all six controls, checks every public package member and rechecks native quality017 over1,630 source inputs and actual CLI/consumer identities. It closes0 with unchanged source, empty process tree/group and no leftover kill. Phase36 extends only cumulative engineering eligibility273600→280800seconds, preserving all original clocks/boot/repair and every other resource bound.


The060 post-staging reserve check withholds commit before further publication work. `admitted-schema-publication-storage-source001` retains that failed observation, the allowlist red and exact archive/final-check controller frames. The published `typing-support-001` body (3,061,740 bytes, SHA2565d216506d81642a27722953a73684979da374604160b4d4adc2ea1bde8b1d850, Git blob613e9410289b242440bb839dd92bd28fc80f46c7 atb130c034d6ba4c4a1f5accef27f21fd7bb925799) is retained by its full manifest, reachable Git object, fsynced verified private mirror and exact restoration reference/README. Restore raw path/bytes/metadata before historical consumers. Final002 rederives both21-root subjects, all controls, every public package member and native quality017 after preservation, checking all four historical references. It closes0 with unchanged source and empty process tree/group. No resource limit or proof/release acceptance is changed.


Checkpoint061 retains849 complete members in `declared-expression-pilot-001/inputs.tar.xz` and its standard gzip JSON manifest. All current model projects, contracts, full proof exports, invalid proofs, checker Lean/C sources, seven development versions and successful/failed controls remain. The omission/corruption controls and final001 rederivation pass. `declared-expression-export-preservation061001-plan.json` retains complete older052/060 benign exports as standard gzip with exact original path/SHA/metadata and unchanged outcomes; restore raw paths before historical raw-only consumers, including older archive collectors that do not know this new preservation plan. `decl061-compiled001..003` share closed identical compiled caches; restore independent bytes and recorded times before historical mutation consumers. No protected artifact is accessed.


Checkpoint062 retains965 complete members in `evaluation-input-pilot-001/inputs.tar.xz` and its standard gzip JSON manifest. All current pure-model projects, exact contracts, full produced exports, invalid proofs, checker Lean/C sources, five development versions, six controls and both cache-stopped proof attempts remain. Preserved exports are rehydrated to complete raw archive paths. `evaluation-input-*-preservation062001..006-plan.json` record raw/gzip identities and restoration metadata; restore raw paths before historical raw-only consumers. `input062-compiled001..007` preserve exact closed compiler artifacts through identical hardlinks; restore independent bytes/timestamps before historical mutation consumers. New060/061 archive-reference files retain exact Git objects, manifests and fsynced full private mirrors; restore original bodies and metadata before historical raw-only archive consumers. Final002 checks six archive references plus the current package and native quality017.


Checkpoint063 retains1,303 complete members in query-evaluation-pilot-001/inputs.tar.xz (6,454,264bytes, SHA256 e44262b2fc81a713196c84aa758d16b747899c3b334ff053ad427db3cf4d91f4), indexed by its complete standard gzip manifest. Exports remain complete and are rehydrated before packing. Checker compiler reuse inherits no application proof acceptance; bootstrap tool paths are read-only provenance, and rebuild/restoration belongs in owned staging. All seven development attempts, cold/weak quota stops, failed/excluded/accepted tool controls and exact one-byte corruption reconstructions remain. query-evaluation-final001 checks all current members and nine Git/private archive references. Recorder sharing query063-recorder001/extra1-1/closed1-1 preserves all raw paths/bytes/ownership with per-path restoration metadata. Evaluation-input, recovery and invocation archive-reference.json files preserve exact published Git objects, complete fsynced private mirrors and original metadata before duplicate worktree body removal. Restore raw historical paths and independent copies/timestamps before raw-only or mutation consumers. No failed attempt gains acceptance; Native quality017 remains applicable.
