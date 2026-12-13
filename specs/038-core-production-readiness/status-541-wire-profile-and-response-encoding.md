# Wire-profile admission and repeated response encoding

The private admission trial checks the actual extracted profile gate and its composition with the public caller. The command profile returns the length-check result unchanged. Legacy command declarations are refused before inspecting actions. With no declarations, the gate follows the result of scanning action effects. The extracted predicate for each action checks whether its command-effect bag is nonempty. The public caller returns an early refusal before running any later admission stage.

The Rust patch moves the existing command-profile serialization and recursive length check into a private helper. It preserves the native action scan and leaves the public caller unchanged. Strict translation and all four emitted Lean modules pass for tree `7c950977e349a06b7803dc6ce3ed35aa3a0ec01a`. Five proof roots pass fresh kernel replay, which rejects a substituted theorem value. The proof of command-profile handling also rejects a version of the emitted gate that bypasses the length helper. [Exact Rust patch](evidence/wire-profile541/wire-profile.patch)

The command serialization and length check, the standard-library iterator's scan result, and construction of the exact legacy refusal remain explicit proof boundaries. The composition still uses the declaration, graph and module-construction contracts. The private Rust trial matches 67,288 complete public reports from the previous candidate and five focused profile controls, including a legacy effect that occurs after the first action.

## Repeated response encoding

Two operations from the interleaved 256-object, eight-step ext4 campaign were reconstructed against the exact admitted program. Both builds regenerate the original response bytes and program bytes before timing the two encoders in isolation. Each estimate is the median of seven round medians, with 256 measurements per round on one pinned CPU.

| Build | Operation | Response bytes | Response encoding (ms) | Program encoding (µs) |
| --- | --- | ---: | ---: | ---: |
| Baseline | 0010 | 104,334 | 0.594 | 0.207 |
| Baseline | 0011 | 104,772 | 0.604 | 0.207 |
| Graph variant | 0010 | 104,334 | 0.593 | 0.206 |
| Graph variant | 0011 | 104,772 | 0.600 | 0.206 |

An extra response encoding costs about 0.6 ms on these inputs. The measured saving does not justify adding session cache state to address the observed resident latency tail. The experiment measures encoders in isolation. Qualification still requires **p95 ≤ 65 ms per frozen cell** on the intended durable deployment. [Interleaved latency diagnosis](status-539-interleaved-latency-diagnosis.md)

[Evidence verifier](evidence/wire-profile541/verify_packet.py)
