# Core038 status 122 — decoder bounds and specialization

The original decimal syntax implies that the expected coefficient is
less than `10^28` and the scale is at most 28. Five theorem roots
now check the bounds used by the pinned original decoder.

| Bound | Checked statement |
| --- | --- |
| Original acceptance | The coefficient and fractional scale follow the original syntax limits. |
| Short path | Every prefix of fewer than 18 total digits fits in 64 bits. |
| Narrow update in the long path | Below the library's switch threshold `(2^64 - 1) / 10 - 255`, appending one decimal digit fits in 64 bits. |
| Wide update bound | Every prefix of a coefficient below `10^28` fits in 96 bits. |
| Fractional continuation | When the final scale is at most 28 and fractional digits remain, the current scale is below 28. |

The replay binds the vendor constants to the exact pinned source. It
compiled two files, verified ten fresh artifacts and 95 pinned imports,
and exported 2,624 declarations. The default kernel accepted all five
roots and rejected a changed `source_bounds` proof. Only standard Lean
axioms are present. Two read-only reviews checked the proof scope and
replay evidence. The first local elaboration failed and is retained.
[Bounds](inputs/decimal122/DecimalDecoderBounds122.lean) ·
[Expected theorem types](inputs/decimal122/Audit122.lean) ·
[Replay evidence](evidence/decimal122/proof.json) ·
[Retained controls](evidence/decimal122/controls.json).

The original decoder also extracted with monomorphization, producing
113 structured bodies. The actual metadata records `ROUND = false` on
the two initial dispatch instances, eight distinct 64-bit digit-handler
instances and four distinct 128-bit handler instances. The inspector
rejected a synthetic change of one of those flags. The listed instances
still contain 20 syntactic references to the rounding helper. Whether
the guards prevent execution of those calls remains an open proof.

Aeneas rejects this specialized output because it requires the named
preset. Charon rejects monomorphization with the preset's tuple and
operation-lowering options. Reproducing the compatible options explicitly
was sufficient for extraction; strict translation remains failed.
[Initial option refusal](evidence/decimal122/specialized.json) ·
[Specialization and translation receipt](evidence/decimal122/primitive.json) ·
[Exact instance inspection](evidence/decimal122/specialized-inspection.json).

A verified archive of one closed 115 proof export reclaimed 25,362,784
apparent bytes. Its complete payload, original metadata and exact-path
restoration are recorded.
[Storage custody](evidence/decimal122/custody.json).

The open decoder theorem must connect these arithmetic premises to
actual byte consumption and intermediate states, then connect the result
to the checked constructor. Production still uses the original decoder.
Full Core integration, latency and production validation remain open.
The readiness ledger stands at 15 complete and 37 open.
[Current readiness assessment](readiness.md).
