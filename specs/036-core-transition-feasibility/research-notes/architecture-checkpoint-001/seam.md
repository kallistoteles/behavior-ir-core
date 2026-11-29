# Frozen trial seam and exactness target

Frozen before the candidate implementation. The first native run deliberately
changes the expected committed child phase to Active. It must fail the actual
valid-finish tests; this is a wrong-result control, not a candidate failure.

## Owners and interfaces

* **Typed kernel:** `Kernel::establish`, `stage`, `confirm`, `invalidate`, read-only
  rows and active membership. It owns typed Parent/Child phases, child ownership,
  active-child sets and their exact history binding. No JSON, Store, I/O or clock.
  Active children have an existing Open parent; each active bucket is exactly
  the children with that owner and Active phase. Unsupported input never becomes
  a new semantic refusal.
* **Session:** existing `Ground` remains the sole private Store and authority
  owner. Its establishment/head/writer/epoch/quarantine behavior remains in place.
  A staged change is not authority. It installs only after matching actual Core
  acceptance. Faults and uncertain acknowledgement invalidate reuse.
* **Original-Core adapter:** `views.rs` normalizes canonical rows and performs the
  typed Child revision projection plus full commit-argument checks. Existing
  `observation::execute_original_with_metadata` retains actual invocation/commit;
  `complete_original` and existing output retain complete original observations.
  There is no independently resident full version map inside the index.

The Child revision is copied from the canonical seed into the typed row, then
updated only after actual matching acceptance. It replaces the old revision
lookup in the independently resident version map. A proposed backend point read
was rejected before implementation because it adds an unnecessary dependency.
The actual accepted new version retains the existing full-payload, revision,
position, parent, head and change-list checks. Canonical records retain full JSON
and metadata. There are no new Store reads or fallback errors.
The independent audit compares the typed projection to canonical reconstruction;
the separate Core version-cache comparison still checks full EntityVersions.

## Obligations retained, with actual candidate functions

| ID | Candidate seam and remaining obligation |
| --- | --- |
| B01 | `eligibility::finish`, Ground selection: complete request/module/policy and fallback. |
| B02 | `Views::{seed,from_versions}`, `reference::state_facts`: arbitrary finite native rows, JSON, absence, metadata and model relation. |
| B03 | `Ground::{check,invoke,quarantine}`: actual subject/writer/epoch establishment and invalidation. |
| B04 | `views::kernel::Kernel::{establish,stage,confirm}` plus Views materialize: exact membership, ownership, revision source and reconstruction. |
| B05 | Actual shared prepared/original evaluator and fresh envelope: equal complete arguments and first error/refusal/commands. |
| B06 | Original Safety establishment and typed preservation, transported through actual projections. |
| B07 | `observation::{execute_original_with_metadata,complete_original}`: all eight observations, exact arguments/identities/context. |
| B08 | Existing encoding/output/create/write/flush/sync: exact successful bytes and performed failures. |
| B09 | Actual Capture/Store and Views confirmation: matching CAS acceptance only, conflict/lost-ack quarantine. |
| B10 | Ground plus actual role/session continuations: compose all above, including fallback, repeated operations and faults. |

Expected end-to-end proposition is fixed: for every finite representable actual
native initial state, request stream and declared host environment, original
establishment and enforced environmental conditions imply equality of actual
candidate/original outcomes and all eight observations, byte delivery and
performed-error effects. It includes exact fallback outside the selector.
No premise may assert the desired child validity, projection or output equality.
The Lean expression must instantiate the actual extracted bodies and relations;
this prose is not a checked root or a replacement for its independently checked
type. C1 stays open until that expression and complete call closure are frozen.

Native dependencies include actual Store/Capture backend, original prepared and
fallback evaluation, module/policy/request decoding, serde JSON/string/number
representations, ordered maps/sets, history/canonical hash and serializer,
authority identity/epoch and error/output/runtime operations. They must remain
visible in fresh extraction; existing helper contexts do not admit them wholesale.
Ordinary host/compiler assumptions are separate from semantic correspondence.
