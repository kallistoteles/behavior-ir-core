# Recursive wire lengths in archived command replay

The exact Rust trial `e7dad7cd4706ded66271f3b1c77bf3a473b2ba3e` reuses the established recursive wire-length check at the start of command archive decoding. Seven emitted definitions match the earlier verified traversal byte for byte. The small Rust extraction helper preserves the typed structural error until formatting, so the proof can use the actual error as the formatter input and retain its path.

The composed theorem starts the archived-command check at the `commands` path and returns the first structural length refusal before decoding the command archive shape. The same theorem connects the recursive check to archived replay. Six new and 56 reused roots pass in a fresh kernel. The replay rejects a substituted proof, and the length correspondence fails when the model uses a different path prefix. The proof uses explicit contracts for represented JSON map order, UTF-8 byte lengths, path construction and final Rust debug text.

Separate optimized Core builds match all 750 archived and current decoder observations. All 74 existing tests pass across six command, record and replay suites. The exact length-check code and adapter also match an independent oracle on 328 bounded inputs. A second build lowers only the numeric limit to 255 to exercise refusals within bounded resources. Its 198 refusals retain the expected first path and complete diagnostic. Both versions of the Rust adapter return the same observations at each bound.

The length traversal and canonical intent order now have source-bound correspondence through archived replay. The remaining archive checks cover JSON shape, type descriptors, command declarations and typed intent construction. Full production qualification remains open.

[Review patch](evidence/archive-length708/archive-length-route.patch) · [Evidence manifest](evidence/archive-length708/archive-index.json) · [Packet verifier](evidence/archive-length708/verify_packet.py) · [Production readiness assessment](readiness.md)
