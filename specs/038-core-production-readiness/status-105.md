# Core038 — checkpoint105: generated string model laws

Four exact laws for the generated string functions now pass expected-type and
axiom checks and fresh default-kernel replay. This closes a bounded model-level
proof step. Core is still not production ready: **15 tasks checked, 37 open**;
no production task was closed and no new product latency was measured.

The earlier strict Aeneas translation stopped on string-to-byte-view conversion. The
private translator now handles the narrowly typed shared string/byte-view and
byte-slice-length cases. Its actual run passed37 typed controls, completed strict
translation without skipped errors, and emitted the five retained output files.
The original input IR and production Rust source remain unchanged.

The published `FunsExternal_Template.lean` is inactive. Admission instead imports
the unchanged concrete `AsciiHelpers101External` model through a two-line wrapper;
its native first-read correspondence remains open. See the
[generated-output note](evidence/native-stdlib105-generated/README.md).

The [compiler integration diff](inputs/shared-str105-integration.patch) shows the
wiring for the separately supplied `SharedStrBytes105` modules and prior097 ABI
inputs. It is not a standalone compiler replacement or a production Core patch.

| Actual validation | Result |
| --- | --- |
| Seven fresh source modules | All compiled successfully |
| Exact byte-view and `as_bytes` results | Checked for every represented string |
| First-element wrapper | Checked using the explicit existing concrete `Slice.first` model |
| Character-boundary wrapper | Checked for every represented string and usize index, including zero, endpoint, out-of-range and signed-byte cases |
| Independently specified theorem types | All four match the frozen RED statements |
| Transitive axiom audit | Only the permitted foundational axioms |
| Fresh default-kernel replay | Accepted the exported proofs |
| Deliberately wrong proof | Rejected by that kernel with a type mismatch |
| Deliberately inverted boundary result | Rejected during exact-type checking |
| Changed, missing and extra companion files | All rejected |

The final admission is `native-stdlib105-admission003`: worker exit0, no resource
stop, unchanged source, and empty owned process tree/group at closure. Its
190.59seconds are **validation wall time**, not Core execution latency. The
selected proof export is18,240,588bytes. Complete source-bound references,
commands, expected roots, checks and limitations are in the
[assessment](evidence/native-stdlib105-assessment004.json).
Both independent read-only reviews qualified this bounded result; their scope
and checked evidence are recorded in the
[review record](evidence/native-stdlib105-independent-review004.json).

## The input-binding repair

Pinned Lean source showed that importing a module can read `.olean.private`,
`.olean.server`, `.ir.sig` and `.ir` alongside `.olean`. The first two proof
attempts checked only the parent package's main `.olean` files. Those attempts
remain diagnostic/elaboration-only; their history is not promoted retrospectively.

Green004 freshly compiled all seven modules and bound all42
produced files. Final admission compiled those sources again and checked the
complete generated inventory before and after each consumer. Its commands omit
`-i`, so the actual final inventory is36files, including the audit module; it is
not a claim that every possible companion kind was produced.

The established checker/replay stack pins the w038 SDK. Earlier elaboration used
the distinct w001 SDK. A preparation correctly stopped when those identities were
treated as equal. Final admission uses the validated w038 compiler/environment
throughout, preserves w001 as historical provenance, and actually compiled the
unchanged sources against the frozen library. A shared version string was not
used to infer compatibility.

## What remains open

These are laws about the generated data model. Native span/provenance, borrow and
caller representation obligations remain open, as does native source
correspondence for the concrete external first-element model. The successful
kernel check does not establish those premises.

Complete typing/admission/execution correspondence, P1–P8/Safety composition,
final durability/recovery/deployment qualification, independent full reproduction
and the complete performance matrix remain required by the existing production
specification. The50/100ms product targets are unchanged. This checkpoint makes
no additional speedup claim and introduces no production runtime machinery.

The next dependency is to use these checked string laws in the existing native
helper/caller correspondence work, while retaining the explicit physical and
external-model premises. The complete production goal remains active.
