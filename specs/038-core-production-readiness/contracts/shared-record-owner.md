# Immutable record ownership candidate065

Every existing backend read and its error order remains. `Backend::record_shared`
is an additive default method: it performs the existing `record(position)` read,
propagates the identical error/absence, and wraps a present complete value in
`Arc`. Existing hosts and interceptors need no implementation change. An override
must implement the same read contract; the owner itself grants no validity,
history, publication or continuation authority.

InMemory stores immutable record owners. Its original owned `record()` still
returns an independent complete clone. The new read returns a clone of the
stored owner, with one unchanged diagnostic read count. Journal dispatch keeps
the same cache mutex, writer lock, refresh, result/error and cache-reset paths.
No serialization, identity, durable write, file/directory sync or retry changes.

Store's bounded two-entry memo retains complete immutable record owners and
successful pure digests. A fresh backend read precedes every lookup. Equal
owners identify the same immutable object while the memo holds a strong owner;
its allocation cannot be freed/reused during that comparison. Different owners
require the original full record equality. A successful equality also permits
retaining the actual read's owner for future equalities. Missing, changed or
failed reads cannot use an old memo entry. Kind/hash success and complete parent,
position/state/head checks remain in their original order.

Consumer mutation uses an independent owned value or `Arc::make_mut`; retained
owners keep the original object unchanged. Sharing backend data across clones
does not share a Store's private validity or memo state. Memo entries and owner
addresses are never serialized or accepted as imported checked flags.

This correctness argument uses safe Rust's immutable ownership and the existing
backend contracts. It is not complete Rust/stdlib/compiler/heap refinement or
native P1–P8/Safety. Those source obligations remain open. The actual work red,
mutation isolation, unchanged-host changing reads, old malformed-record/read
error/order controls, full canonical suite and byte-exact endpoint comparisons
are required before adopting this native candidate. Allocation and whole-operation
latency must be measured independently; the409→0 focused read result alone does
not establish the50/100ms production goal.
