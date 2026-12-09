# Measured transition handoff

The same compiled Store and backend code ran both paths. Store supplied an immutable transition and its checked digest on every operation. The control called the ordinary backend method, which hashes the record again and retains its own copy. The candidate called the method that reuses the digest and retains the original immutable record. The Journal used the composed serializer in both arms. [Probe](inputs/transition140/compare.rs) · [Run receipt](evidence/transition140/result.json.gz)

| Backend call | Measured pairs | Ordinary path median | Reuse median | Median paired saving |
| --- | ---: | ---: | ---: | ---: |
| In-memory, 256 objects | 24 | 5.428 ms | 0.055 ms | 5.376 ms |
| Journal on tmpfs, 256 objects | 4 | 8.103 ms | 2.172 ms | 5.931 ms |

The in-memory run used eight warmup pairs and alternated the order of the two arms. Reuse was faster in every measured pair. Timing starts at backend dispatch and stops when the backend returns. Store preparation, the initial digest, observation comparisons, and fresh-process replay are outside that interval. Both arms used the same optimization-level-1 library.

The normal commits produced equal replies, diagnostics, bundles, transition records, heads and exact histories. The reused record retained its original allocation in both backends. Both paths gave the same result for a moved parent and the same error for an invalid claimed digest, leaving the head and next record unchanged. All five Journal files matched byte for byte, including the original creation file. A fresh process read the same four transition records and exact head. [In-memory observations](evidence/transition140/memory.json) · [Journal observations](evidence/transition140/journal.json) · [Fresh reopen](evidence/transition140/reopen.json)

The first probe build failed because its forwarding adapter supplied an extra argument to `removed_at`. The repaired probe keeps the subject library unchanged. The retained failure belongs to the probe setup. [Failed build receipt](evidence/transition140/compile-refusal.json.gz)

This establishes a reduction in duplicate backend work. The disk-backed end-to-end comparison, full observation matrix for the candidate, and 50/100 ms latency acceptance remain open. The measured saving is small compared with the remaining 61–67 ms median gap in the previous large-cell run. [Latency budget](status-137-latency-budget.md)
