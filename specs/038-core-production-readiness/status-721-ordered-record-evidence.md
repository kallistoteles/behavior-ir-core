# Ordered decision evidence during archive replay

Stage 721 checks the shared decision evidence validator on exact trial tree
`bb0ff02f88d4bd7cb4137e169c04a477fa6452d2`. The [review patch](evidence/ordered-record-evidence721/ordered-record-evidence.patch)
changes only `crates/behavior-core/src/record.rs` relative to the Stage 719 trial.
The earlier implementation returned from inside nested loops, which strict
extraction could not translate. The trial expresses each check as an ordered
scan and preserves the existing record format and diagnostic text.

## What was checked

The extracted validator checks reasons, trace steps, derived entries, changed
cells and lifecycle events in that order. The Lean model states the same
short-circuit contract. Within a scan, acceptance requires every entry to pass,
and a refusal reports the first entry that failed. The trace proof also covers
the order of the outcome, step hash, phase, optional emission and role, and
rescale checks. The final theorem composes these scans with the previous
source-bound archive replay route and canonical command intent construction.

A fresh Lean kernel accepted 267 roots, including 25 new and 242 carried
forward. The theorem statements name the remaining library relations, including
the internal outcome and failure decoders, facts parsing, rounding and scalar
number parsing, and the standard-library result predicate. The proof checks
the actual ordered validator with those named boundaries. A model that skips the
first refusal and a deliberately mismatched proof both fail their checks.

Separate optimized Rust builds agree byte for byte on 5,274 public
observations through text parsing and owned and borrowed validation. The
campaign retains the 5,132 Stage 719 cases and adds 142 evidence cases, split
evenly between archived and current records. Of the total, 471 are accepted
and 4,803 are refused. All 74 tests in the six existing replay and command
suites pass on the new trial.

The shared validator and its archive replay composition have stronger
source-bound coverage. Whole-record correspondence still requires the named
codec and semantic boundaries, including the current typed action path.
The full quality, latency, recovery and package pipeline uses the separate
Stage 719 candidate. There is no end-to-end latency result for this Stage 721
trial.

The [evidence index](evidence/ordered-record-evidence721/archive-index.json)
binds the extraction receipts, Lean source and control runs, and the exact
native input and result files. Run the
[offline verifier](evidence/ordered-record-evidence721/verify_packet.py) from a
directory containing that evidence packet and the review patch.
