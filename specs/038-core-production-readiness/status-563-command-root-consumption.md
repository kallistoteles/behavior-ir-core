# Stage 563 — The command section leaves room for the enum read

In the command profile, the public module decoder visits `commands` before `enums`. The extracted command section now has a theorem for the exact root-object update when the section returns. It adds precisely the `commands` key to the root's consumed-key vector. The map and path remain unchanged, and any nested field parsing leaves that root projection intact.

If the original root has room for two more consumed keys, the command section leaves room for the enum read. This supplies a caller-side bound for the [bounded enum theorem](status-561-bounded-enum-consumption.md). The remaining composition must establish capacity at the public root, including the version-field read, and carry the result through public module assembly. The command theorem assumes a returned result for that section and the listed map, path and diagnostic contracts.

Strict Rust extraction succeeds on the same Stage 551 source as the enum and public-route proofs. Both theorem roots replay in a fresh default Lean kernel and a forged capacity proof is rejected. The result addresses the root state update, leaving the full command payload and type correctness to their semantic contracts.

The [evidence packet](evidence/public-enums-and-command562/archive-index.json) holds the command extraction, named axiom list, proof and replay receipts.
