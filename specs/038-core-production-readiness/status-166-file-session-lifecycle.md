# Stage 166 — File-backed Session invalidation and recovery

The exact file-backed release build recovered an accepted transition after its original process aborted before writing a reply. A separate recovery attempt rejected an otherwise valid reply belonging to the competing operation at the same parent. The accepted history and response identities were preserved.

## Tested boundary

The driver links the five verified Stage 165 release libraries from commit `29bc261f80842fdfe0000680573b19db0a382d52` and tree `245551cf376c2b726c70d86e11f6d8e5dde37e5a`. The two archived fixture sources match their previously published checksums. The new driver adds a process-abort point after native `Session::commit_with_recovery` returns and before reply delivery. The build request and artifact hashes bind the actual driver and native libraries. [Release build](status-165-exact-source-resident-matrix.md) · [Driver sources](evidence/lifecycle166/driver.tar.gz) · [Build receipt](evidence/lifecycle166/build.json.gz)

The profiles use isolated tmpfs and one CPU. The program and contention cases each start with 256 objects and an eight-step prefix. Expected observations, history identities, response hashes and command multiplicities were bound to immutable prior evidence before running the driver. [Prospective limits](evidence/lifecycle166/profile.json) · [Frozen expectations](evidence/lifecycle166/expected.json.gz)

| Case | Observed outcome |
| --- | --- |
| Program change with unchanged state | Establishment without the archived program returned `SESSION_PREFIX_INVALID`. With both programs, two events advanced history while preserving state. The earlier prepared operation returned `SESSION_HISTORY_MOVED`. |
| Two sessions prepared at the same parent | Exactly one publication event advanced history. The losing Session kept its retained recovery support, but retrying it in a fresh process returned `SESSION_OPERATION_CONFLICT`. |
| Reply write and final flush errors | A write to `/dev/full` returned ENOSPC. The flush sink wrote all 104,332 bytes and then received EINVAL when syncing `/dev/null`. Both errors left the Session committed and undelivered. Successful retry and fresh-process recovery returned the same bytes. |
| Process aborted before the reply | The original process exited via SIGABRT after commit returned. The output directory was still empty. A fresh process recovered all 104,332 original bytes in 1.37 s with no additional event. |
| Saved reply belongs to a different operation | A copy of the retained recovery support contained the valid response from the losing preparation. The native recovery path returned `SESSION_OPERATION_OBSERVATION_INVALID`. It wrote no reply and left all accepted journal files byte-identical. |

The program-change and contention cases matched all eight original observation values on each of three accepted transitions. The independent recheck matched all 14 archived contention products. It reconstructed the same-state event identities, four distinct command occurrences from two repeated intents per event, and the original command stream hash. The two failure variants retained exact history and reply evidence from the original fixtures. [Independent audit](evidence/lifecycle166/audit.json.gz) · [Historical contention evidence](evidence/endpoint152/competing-products.json) · [Historical program-change evidence](evidence/endpoint153/same-state-audit.json)

The first supervisor stopped at its pre-restart comparison because the historical product manifest did not list the empty `writer.lock` file. The continuation verified that extra file explicitly and resumed at the retained abort checkpoint using the same binary. The corruption check used a dedicated copy. [Continuation receipt](evidence/lifecycle166/continuation.json.gz) · [Raw process evidence](evidence/lifecycle166/process-evidence.tar.gz)

## Evidence and remaining qualification

The public record includes 70 retained files. Reassemble the archive by concatenating its ten chunks in the order listed by the index. The verification script checks the chunks, reconstructed tarball and every member's size and digest without extracting files. [Archive index](evidence/lifecycle166/retained-products-index.json) · [File manifest](evidence/lifecycle166/retained-files.json) · [Verification script](evidence/lifecycle166/verify-archive.py)

These cases establish specific native behaviors on the exact candidate. The process-abort test preserves the running kernel and filesystem, so it leaves the ext4 crash and power-loss requirements open. Requalification still needs the required storage reserves and an active allocation. The tested program change also leaves semantic-profile, policy, source-release and broader dependency-invalidation cases open. The four physical latency cells, complete deployment lifecycle, actual-source P1–P8 and independent release closeout remain required. [Physical admission](evidence/resident165/admission.json) · [Frozen release workload](inputs/performance.json)
