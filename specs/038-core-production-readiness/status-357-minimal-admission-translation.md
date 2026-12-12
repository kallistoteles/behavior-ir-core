# Stage 357 — One isolated whole-module diagnostic removed

An explicit field lookup in `effect_target` replaces the closure that crossed the borrowed field lookup boundary. It makes the successful type clone and the `UNKNOWN_FIELD` error explicit at the existing call site. The experiment changes one function in the Stage 340 analysis tree. It preserves 760 complete native observations across separate binaries and removes exactly one primary translator diagnostic from whole-module admission. The other 16 messages and their owning functions match the control. This result isolates the reduction seen in Stage 348. [Stage 348 comparison](status-348-generated-core-boolean-proof.md)

| Diagnostic trial | Primary messages | Added messages | Native observations |
| --- | ---: | ---: | ---: |
| Stage 340 control | 17 | — | Frozen reference |
| Explicit field lookup only | 16 | 0 | All 760 byte-identical |

The first translator launch lacked its temporary directory. The retry checks and uses the same Charon output, whose acquisition passed. The native source check also confirms the same two inherited `rustfmt` changes in the reference-constructor branches.

## Targeted lifecycle comparison

Comparing the reserved field name against the exact two UTF-8 bytes preserves all 150 lifecycle observations and 11 existing tests. The additional ten boundary cases reproduce all diagnostic bytes. Only `id` reaches `RESERVED_NAME` in that set. Qualified Aeneas stops during its shared-string prepass because Charon provides an opaque `core::str::as_bytes` body. The `{str}` include pattern also leaves that inherent method opaque. The matcher implementation handles inherent method paths through the wildcard matching path. [Shared string loan diagnosis](status-353-lifecycle-shared-string-borrow.md)

The experiments leave 16 whole-module translation diagnostics and the complete deployment qualification open. The attached comparison records both source patches and the exact native and compiler outputs. [Evidence and verifier](evidence/minimal-admission357/)
