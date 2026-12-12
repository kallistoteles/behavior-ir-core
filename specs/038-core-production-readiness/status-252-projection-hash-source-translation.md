# Stage 252 — Projection digest and source translation

Four staged Rust versions retain the exact projection digest. The independent recipe encodes the source tag and payload, the entity name, item count and ordered field or derived items. The native comparison covers 3,584 cases per version, including empty lists, repeated items, Unicode, embedded NUL and mixed items. Each candidate and its parent use different compiled libraries and programs. The unchanged admission suites match 202 module fixtures, 512 full graph outcomes and 91 focused Rust tests on each candidate. [Native receipts](evidence/projection-hash-translation252/audit.json)

| Trial | Source change | Strict focused translation |
| --- | --- | --- |
| 247 | End each mutable encoder borrow before the next write | Source branch contexts fail to match |
| 248 | Join owned encoders returned by named branch functions | Source branch contexts fail to match |
| 249 | Return the finished result from each source branch | First diagnostics move to item binding and nested iterator borrowing |
| 251 | Read each item by a checked index and pass it by value | Exit 2 with 0 emitted files |

The focused runs use the same strict settings and 6 GiB bound. Each Charon capture contains the complete rooted `projection` body and its actual staged source. The indexed trial reports `Found a case of unsupported nested borrows`. The trials establish exact native digest agreement for the recorded cases. A mathematical correspondence for the complete encoded digest and the remaining admission paths stays open. [Patches and source-bound captures](evidence/projection-hash-translation252/archive-index.json) · [Earlier whole admission boundary](status-246-operand-traits-and-admission-diagnostics.md)
