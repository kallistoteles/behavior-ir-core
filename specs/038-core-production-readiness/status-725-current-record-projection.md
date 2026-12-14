# Current decision record projection and check order

The isolated Rust trial `b73be685e00ef4456872f978330ccf710cecec6e`
keeps the existing record 0.8 validation order. Decode runs before header,
reason and trace-field checks. A successful record reaches the shared
validator through an owned projection. Every trace occurrence retains its ten
common fields in stored order. An omitted command archive produces the three
empty arrays. An explicit archive is carried through as supplied.

Eleven correspondence statements replay in a fresh default Lean kernel.
The extracted shape checks require a JSON array in the parent `universe`
field, including an empty array, and reject an explicit `null` in the checked
evidence fields with the original code and message. The proof uses explicit
library contracts for JSON lookup, allocation, map operations and iterator
search. The decision composition is conditional on five phase contracts for
decode, header, reasons, trace validation and the shared validator. Each
failure returned by a phase keeps its exact value and suppresses later checks.
Fresh replay rejects a deliberately invalid proof. The unchanged
correspondence also rejects models that reverse header and reason checks or
treat explicit `null` as omission.

Separate optimized Rust builds agree byte for byte on all 5,466 public
observations across text, owned value and borrowed value. The comparison
includes 497 accepted records, 4,969 refusals and 28 admitted identity checks.
Seventy directed cases cover both complete-state formats, including an omitted
command archive, explicit null, invalid parent data and competing child
errors. All five existing projection tests pass on the final trial. An earlier
observer assertion assumed the archive field was always present. The packet
retains that failure and the final comparison handles an absent archive as
an empty list of command intents.

Four earlier strict translation attempts remain in the packet. They reached
early return in a borrowed loop, function pointer encoding, borrowed region
joins and the missing iterator collection model. The successful translation
uses the owned projection loop and declares the five phase boundaries
explicitly. Compiler type and borrow checks remain enabled. The native and
proof subjects share the exact final Rust tree. Full correspondence for those
phase bodies, scope beyond record validation and release qualification are
open. The latency measurements on the earlier release trees are independent
of this trial.

The [review patch](evidence/current-record-projection725/current-record-projection.patch)
is restricted to `record.rs`. The
[offline verifier](evidence/current-record-projection725/verify_packet.py)
checks the archived source patches, raw extractions, proof receipts and native
products against the [packet index](evidence/current-record-projection725/archive-index.json).
