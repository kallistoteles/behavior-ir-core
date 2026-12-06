# Checkpoint104: actual Rust string-library bodies and a precise translation gap

2026-12-06 UTC. **Core is not production ready.** This increment advances the
actual-source investigation for T007/T012/T039. All15checked/37open task counts,
production Rust, native quality and measured latency remain unchanged.

## Result

Strict Charon extraction now acquires the actual Rust library implementations
of `str::as_bytes` and `str::is_char_boundary`. The unchanged Aeneas translator
cannot yet turn those implementations into Lean: it rejects their shared
`&str` to shared `&[u8]` transmute. No Lean files or new theorems were produced.

| Stage | Performed result |
|---|---|
| Rust source binding | Eight previously bound read-operation spans plus the162-byte UTF8 scalar test match between the pinned native and analysis sources. Whole files differ. |
| Actual library extraction | Three complete local probe bodies and two nonlocal library bodies are Structured; type, borrow and normalization checks remain enabled. |
| Remaining dependencies | Twenty-three nonlocal declarations remain opaque. This is not a complete transitive-library extraction. |
| Strict Lean translation | All28prepasses complete; Aeneas exits2 on one unsupported operation kind. Outer controller exits1. |
| Input/runtime checks | Exact IR bytes and required GC settings verified after Nix; no resource stop; sources unchanged; empty process tree/group. |

The [complete acquired IR](evidence/native104probe.llbc) is160804bytes, SHA256
`1ab84d947a175f5c04313cfffba44f6cdb2fa50d952b8102c9fc3436d7547aa0`.
It comes from the [three small probes](inputs/native_library104.rs) with the
strict Aeneas preset, default sysroot, promoted local MIR and errors on warnings.
Only `core::str` and `core::num` transparency was added. No extra opacity,
exclusions, skipped checks or IR-body edits were introduced.

Embedded Rust standard-library documentation/source spans originate from
[analysis revision923c95](https://github.com/rust-lang/rust/tree/923c95cdf5ba65cea505aa2ea829f578e1506ed8).
The upstream [MIT license notice](evidence/native104-RUST-LICENSE-MIT.txt) is
retained with this generated evidence. Selected source definitions are compared
against [native revision48a229](https://github.com/rust-lang/rust/tree/48a229ceaefd4985c50990b14116b6d856af0985).

Nonlocal declarations22/23 are actual `is_char_boundary`/`as_bytes` bodies.
Their external `source_text` is null; signatures and compiler source spans are
retained rather than invented. The scalar byte cast and comparison against-64
appear inline with the corresponding analysis-num source span. There is no
separate extracted scalar declaration.

## What the failed translation tells us

The exact diagnostic is `transmute<&'_ [u8]> on &'_ str`, at analysis
`library/core/src/str/mod.rs:516:17-516:37`. The source implementation of
`as_bytes` uses a reference transmute. The same operation appears inline in
`is_char_boundary`. The later method-error messages cascade from that operation;
they do not establish six separate causes.

The post-Nix hash matches the complete acquired IR and the required GC marker
matches. This is an actual unsupported operation in the pinned translator,
not an input-handoff failure, Core semantic counterexample or resource result.
The complete [stdout](evidence/native104-aeneas-stdout.txt) and
[stderr](evidence/native104-aeneas-stderr.txt) are retained without filtering.

See the [acquisition assessment](evidence/native104-acquisition-assessment002.json)
and [failed translation assessment](evidence/native104-aeneas-assessment002.json).
The [scalar source binding](evidence/native104-num-source-binding001.json)
records the exact native/analysis operation and complete source identities.
Both independent reviewers inspected actual execution/source bindings and
complete IR/logs. They did not rerun extraction or translation independently.

## Controls and retained limits

Three initial controls reject the old opaque body, a local same-name body and a
wrong namespace. Broader orchestration controls then exposed four real
false-acceptance cases: empty source, another root's source, an opaque local root
and a local error. After repair, all19controls pass. An intermediate fixture
fsync error remains failed. The tests use fake compiler metadata and do not
supply native or proof evidence. The first controller preceded those broader
tests; its initial ConstitutionIII history is not retrospectively rewritten.

The separate one-off Aeneas script retains incomplete whole-orchestration
qualification. Its initially misplaced workspace was prepared but never run;
both reader guards reject that path. The corrected workspace and actual
sealed-input controls preserve the existing path guards. The19earlier controls
are not claimed to qualify this separate script.

Two completed103proof exports and29closed supervisor-source copies were retained
through lossless gzip custody before raw retirement. Complete decode/EOF/hash,
CRC controls, durable metadata and identity checks passed independent review.
Historical raw-only consumers must restore exact bytes and mode/uid/gid/atime/
mtime first. Physical/per-run limits and original cumulative clocks remain.

## Next source obligation

Establish a narrowly typed read-only string-to-byte-view bridge, including its
data, allocation/provenance and borrow-lifetime relation. Then rerun the unchanged
two-method source experiment and prove the emitted definitions correspond to
the existing read models. A type-changing shared-reference operation cannot be
made sound merely by accepting its target type; existing borrowing invariants
must be preserved. General transmute support, a general machine-memory model or
a verified-compiler project are not required by this experiment.

The existing ordinary-compiler boundary remains. Any primitive contract must be
explicit, source-bound and justified under concrete valid/readable input-span
premises, rather than assume the desired application result. Until that relation
is established,103's Unicode/helper proofs remain conditional model results.

Complete language/actions, actual-source P1-P8/Safety, authority/Session,
observations/identities, durability/recovery/deployment, lifecycle performance
and independent release remain required. Native954/quality022 and079's large
cell p50=164.937ms/p95=197.334ms remain unchanged against50/100ms targets.
Full private source/tool/execution packets remain local; this publication is
research evidence, not the complete independently reproduced production release.
