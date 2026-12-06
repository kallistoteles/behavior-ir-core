# Core038 — checkpoint106: actual helper library dependencies

Core is not production ready. The task ledger remains **15 checked / 37 open**.
No production Rust change, product latency measurement or production task closure
was made in this checkpoint.

The unchanged isolated099 candidate helpers were extracted with concrete
`core::str`/`core::num` dependencies. Charon succeeded; the original body-acquisition
inspector failed because no separately named `is_char_boundary` body was emitted.
The producer is CLOSED with worker exit1, unchanged source and an empty owned
process tree/group. This remains a failed acquisition predicate.

Read-only inspection found boundary-related byte operations in the concrete
library `get` implementation, including source spans into the string module.
This motivates inspecting the actual inlined representation; it does not prove
its semantic equivalence or retrospectively satisfy the failed named-body gate.

A separate diagnostic validator preserves the complete source, exact helper
texts/roots, strict extraction options and checking requirements. The proposed
replay uses the entire unchanged IR and retained105 translator. Both independent
source reviews found no must-fix within that explicitly diagnostic scope.
Neither review constitutes execution or proof qualification.

The replay has **not run**. Preparation001 lost its process handle without a
captured terminal result and is retained as incomplete. A fresh preparation002
actually exited1 at the prospective storage admission check
(`ProspectiveRootFloor`), before input copying, compiler restoration or a Native
run. At observation the Root volume had about7.3GiB free, below the unchanged
8GiB admission reserve. No limit was reduced and no unqualified cleanup occurred.

The immediate next step is qualified storage recovery followed by the same strict
diagnostic. Production source correspondence, physical/borrow/caller premises,
full P1–P8/Safety composition, authority/session integration, durable publication,
recovery/deployment qualification and the complete performance matrix remain open.
See [the evidence assessment](evidence/helper106-assessment001.json).
