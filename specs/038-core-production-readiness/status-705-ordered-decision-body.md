# Ordered decision body validation

The exact Rust trial `0a04e496dac6df43125a5043fa7b20b71bacb3c5` exposes the first shared body checks. The command archive is decoded first. A refusal with commands, changed cells or lifecycle events is rejected before facts are read. Present facts are checked for every outcome except `INVALID_INPUT`. The remaining evidence check runs after these checks succeed. The accepted result retains the exact decoded command bag.

Strict Rust extraction covers the command result, partial-effects guard, facts gating and evidence call. Six new and 23 rebound roots pass in a fresh Lean kernel. The archived replay theorem composes this order with the previous version, header and canonical identity checks. The command decoder, facts parser, remaining evidence check and command error formatting have explicit correspondence premises. The current record validator and archived JSON shape decoder remain separate premises of the composed replay theorem.

Independent optimized baseline and trial builds agree exactly across 432 directed cases, with 33 accepted and 399 refused. The cases combine three decisions with empty, populated and malformed command archives, optional changes and lifecycle, three facts cases and valid or invalid reasons. They exercise both archived and current records through the text, owned value and borrowed value routes. The matrix checks the first diagnostic and compares the complete accepted record and exact command products between builds.

The trial is separate from the packaged release candidate. This evidence closes the scoped ordering theorem. The bodies of the dependent validators, current record correspondence and complete production qualification remain open.

[Review patch](evidence/ordered-body705/ordered-decision-body.patch) · [Evidence manifest](evidence/ordered-body705/archive-index.json) · [Packet verifier](evidence/ordered-body705/verify_packet.py) · [Production readiness assessment](readiness.md)
