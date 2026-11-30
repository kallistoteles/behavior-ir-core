# Closed source-subject archive

The14 subjects listed in cleanup-subject-archive001-manifest.json are retained as deterministic lossless gzip files. Decompress to a separately owned staging location and check the recorded raw byte length/SHA256 before auditing the original receipt's source_subject_ref. The original raw files are also available at Git commit b529897d with their original paths. This changes storage representation only; every receipt and unique source-subject byte remains retained. No proof export, runtime source or protected artifact was removed. The result records performed decompression verification and reclaimed duplicate representation bytes.

Archive002 likewise preserves the closed Session/journal/operation subjects listed in its manifest, with original raw paths at09f5b2fbee53424261d48e9334e88edf14b2a27a. Each decompression was checked before the redundant raw representation was removed.

Receipt archive003 preserves the three older incomplete canonical001/002/003 receipts as verified lossless gzip, with raw Git blobs at61819906. The completed canonical004/010 receipts remain raw. Dedup002 preserves every immutable recorder snapshot path/byte through identical hardlinks; do not modify snapshot aliases in place. See the corresponding manifests and cleanup-evidence-reclamation003-result.json.

Additional closed incomplete canonical005/007 receipts are losslessly compressed with raw hashes and published original commit in cleanup-receipt-archive004-manifest.json. Restore/decompress into owned staging when checking historical raw paths; do not edit retained evidence in place.
