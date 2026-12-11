# Stage 211 — Initial Journal and signed-migration recovery on the combined tree

The combined Journal tree `b760632c3e5698fda7a040a9da3500a9777db7dd` recovers the first publication in Legacy and V2, and the signed schema migration across the recorded block cuts. The native probes link the exact combined Core, Store and public facade artifacts used for Stage 207. The source matches the repository and package checks in Stages 209 and 210. [Native receipts and captured inputs](evidence/combined-recovery211/archive-index.json) · [Independent audit](evidence/combined-recovery211/audit.json)

| Operation | Block-entry prefixes | Incomplete-write selections | Negative controls |
| --- | ---: | ---: | ---: |
| Legacy initial publication | 16 | 20 | 1 |
| V2 initial publication | 16 | 20 | 1 |
| V2 signed schema migration | 34 | 48 | 6 |

Each initialization fixture contains 256 objects and 128 references. In each format, 14 recorded prefixes and all 20 incomplete-write selections reopened with no published creation and created the exact original on retry. Two prefixes reopened the accepted creation. The same initialization request recovered the exact original without appending, and a different valid genesis received the creation conflict. Both formats refused an accepted image whose reference relation was removed. The independent audit derives all entity content hashes, the genesis identity, the MuHash state identity and the complete reference relation from the publication bytes.

The signed migration recovered the absent, support-only and accepted cases against its exact in-memory reference. Fresh processes checked missing support, absent migration, altered signatures, a context mismatch and substitution of a different valid approval. OpenSSL independently checked both valid approvals and their malformed controls. The original security policy uses a test key. [Previous signed fixture](status-198-signed-migration-recovery.md)

For all 154 ordinary images the independent upstream replay matched the applied block bytes. The capture uses Linux 6.18.66 x86-64, private loop devices and the kernel log-writes target. The test ext4 filesystems use ordered data and barriers. The external backing guest disk reports virtio write-back caching. The cases assume completed flushes are honored and vary selected complete writes before the next flush. Actual power-loss behavior of the intended storage device, full P5 and final release acceptance remain open. [Journal contract](contracts/journal.md)

The archive contains both controller profiles, the kernel log bytes, base ext4 images, exact creation and migration products, build receipts and the pinned independent replayer sources. The initial creation harness used direct serialization for an index reference type, which required switching to its existing JSON accessor. The first signed nonprefix auditor invocation used an extra argument. The archive retains the initial creation compiler diagnostics.
