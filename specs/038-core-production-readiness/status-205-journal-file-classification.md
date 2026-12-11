# Stage 205 — Refusal of nonregular Journal publications

The Linux Journal now reaches its existing file-type check when opening a publication path that names a FIFO. On the merged runtime, the read-only open could wait for a writer before reaching that check. The repair supplies the platform nonblocking flag on publication reads. A reader still uses the opened descriptor for classification, bounded decoding, and the file and directory synchronization barriers. PR 48 targets the runtime research branch and is open at publication. [PR 48](https://github.com/kallistoteles/behavior-ir-core/pull/48) · [Qualified candidate](https://github.com/kallistoteles/behavior-ir-core/tree/524f0f4207511466f71e3b9d528837f1835dc3a5)

## Results

| Check | Result |
| --- | --- |
| Regression against the exact runtime merged by PR 46 | The existing reader exceeded the test deadline |
| Candidate Journal integration | 24 passed on tmpfs and 24 on local ext4, including cold open and recovery-support lookup |
| Candidate composed with PR 47 | 25 Journal tests passed on each of tmpfs and local ext4, including both new regressions |
| Combined Journal process recovery on local ext4 | All nine standard cases passed |
| Combined Store unit suite | 99 passed with five pre-existing ignored diagnostics |
| Source-bound Lean checks | Five roots and their expected types passed, including the rejected blocking control |
| Locked dependency graphs | Workspace and external consumer metadata resolved with their original lockfiles and pinned libc versions |
| Hosted repository gates | All 13 stages passed with 2,006 Rust test pass occurrences and 34 ignored occurrences |
| Hosted consumer | 143 test pass occurrences |

The hosted checkout was f1c661f8d537f1a22c1d5e0480ffb8ad4efba941, with the exact candidate tree b7c47114c339aeae990569c3a81646b99f1ca9b3. The separate local composition used tree b760632c3e5698fda7a040a9da3500a9777db7dd, formed by a clean merge of the two PR heads against 395c6fc2296cce60b85f1c0f28ec9577437c5292. The lockfile check ran with Cargo's locked mode for both the workspace and the separate consumer. The original consumer attempt lacked four registry archives. They were fetched into an owned cache and checked against the existing lockfile checksums before the final offline resolution. [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48767938337) · [Evidence index](evidence/journal-file-classification205/archive-index.json) · [Independent audit](evidence/journal-file-classification205/audit.json)

## Scope

The scoped Lean result relies on the Linux behavior of a read-only nonblocking open of a FIFO and on metadata describing the opened descriptor. The regular-file branch composes with the previously checked repository reader and its persistence barriers. The local ext4 checks use the existing guest storage configuration. Qualification of the intended deployment device under power loss, complete P5 and the broader production-readiness requirements remain open. [Journal contract](contracts/journal.md) · [Readiness ledger](readiness.md)
