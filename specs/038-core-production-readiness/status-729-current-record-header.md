# Current decision record header verification

The isolated candidate `8a5943ea401b7dadde8724ffddaa0e4190a0747b`
expresses the record header predicates as typed checks. The change addresses
shared borrow joins that stopped the earlier Rust-to-Lean translation. The
record header, both helpers, shape checks and projection now translate with
compiler type and borrow checks enabled.

The extracted header agrees with the specified check order. It first checks
the record and validation profile, then rejects explicit null in the named
header fields, then checks the command archive/profile pair. The parent
universe and refused-input body rules follow, with the action hash null check
last. The theorem preserves the exact first diagnostic and composes through
the current public record validation entry. Named primitive contracts cover
string conversion and comparison, JSON operations and collection traversal.
Four record phase contracts remain for decode, reasons, trace validation and
the shared validator.

A fresh kernel accepted 16 statements, including the 11 projection and shape
statements rebound to the new extraction. It rejected a deliberately invalid
proof. Reversing the rule for an absent semantic profile and supplied archive
also fails the unchanged correspondence.

Separate optimized builds agree across 5,486 public record observations and
all five existing projection tests pass. Twenty new cases exercise competing
validation errors in both supported current profiles. The isolated trial and
the qualified archive candidate differ only in `record.rs` across 1,683
tracked paths. The release assessment retains the production requirements and
the performance results for the earlier exact release tree. [Release candidate assessment](release-candidate.md)

The [review patch](evidence/current-record-header729/current-record-header.patch)
and [offline verifier](evidence/current-record-header729/verify_packet.py)
bind the comparison, extraction and proof receipts to the trial source.
