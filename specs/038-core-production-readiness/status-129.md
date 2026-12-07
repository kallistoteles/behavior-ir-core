# Core038 status 129

The Store candidate constructor in this isolated build reuses the
preliminary transition hash after the original content validation and
an ordered comparison with the value it hashed. External claim
constructors continue to derive and verify the identity from their
decoded content. The reuse path computes the hash internally and
falls back to the original derivation if decoding changes the value.
[Two-file candidate](inputs/candidate129/reuse129.patch).

In the direct constructor comparison, all 402 construction cases and
12 external claim cases matched the original outputs and errors.
On the two captured native transitions, the construction medians
were 7.645 and 7.661 ms for the original path and 6.741 and 6.730 ms
for reuse. The medians come from seven alternating rounds with 24
operations per round.
[Constructor data and timings](evidence/candidate129/probe.json).

The first variant erased errors to strings at the new constructor
boundary. Review identified the library typed-error requirement.
The revised constructor retains three transparent error variants and
Store converts them to the existing bundle error payload. Its normal
`CommitBundle` decode, hash and candidate operations matched 200
original results, including the error messages and four accepted
cases. Work accounting under the optional validation feature was
reviewed in the source.
[Scope and review](evidence/candidate129/review.json).

The rebuilt typed Store, Engine and Safety-model dependencies passed
the full durable fixture for two operations at 256 objects and an
initial eight-step history. The executable matched all 22 non-timing
products byte for byte against the prior run, including the eight
complete observations and the separate restart. The restart
redelivered the same response and left the history length unchanged.
The two measured product operations took 166.127 and 176.871 ms.
Both exceed the proposed production latency targets. A causal
endpoint speedup remains unestablished by these separately timed
diagnostics.
[Full result and exact runtime custody](evidence/candidate129/summary.json).

The build reused the recorded Safety-model release context from the
normal 079 recipe. Native stages ran within the current resource
limits, with the larger intermediate artifacts on an explicitly
accounted memory filesystem. A durable archive retains all six
checked binaries. The retained failed attempts include the fixture
inclusion error, a local disk limit stop, and missing release
environment values in the first model build. The successful result
resolves the original endpoint recipe's relative source path and
uses the same recorded model inputs.
[Normal and stopped receipts](evidence/candidate129/typed-build.json.gz),
[typed Store and model build](evidence/candidate129/typed-store-probe.json.gz),
[endpoint receipt](evidence/candidate129/typed-endpoint.json.gz),
[binary archive receipt](evidence/candidate129/retained-binaries.json).

The original production sources are unchanged. Whole-language
correspondence, optional-feature validation, the frozen latency
matrix and the release gates remain open. The readiness ledger
stays at 15 complete and 37 open.
[Current readiness assessment](readiness.md).
