# Kernel gate data model

- **Id**: finite owned byte sequence; Core-domain IDs are nonempty UTF8 with exact byte identity. Parent/Child namespaces remain separate. No numeric interning or fixture limit.
- **Parent**: ID, exact Open/Gone/Abandoned phase and retained normalized version/frame data where represented.
- **Child**: ID, owner ID, Active/Terminal phase, u64 revision and creation position; unrelated represented fields remain unchanged.
- **RawWorld**: finite typed parent/child rows and parent coordinate. Structural initialization checks uniqueness within each namespace, owner existence and representable complete active counts. It grants no host/history authority; Core-domain normalization remains separate.
- **KernelState**: private structural representation plus exactly one count bucket per Parent. Every count equals independent active-child cardinality; unknown parent differs from known zero. Lifecycle Safety is an additional predicate, not an invented finish guard.
- **FinishBinding**: Missing or requested typed identity, preserving wrong-entity versus unknown-Child distinctions; unsupported native forms are a separately classified route.
- **SemanticDecision**: binding refusal or ALLOW containing one phase assignment old→Terminal, even when unchanged; ordered commands are empty for this exact action.
- **Candidate**: preparation error, or provisional next position, changed-version data, proposed state and exact updated views. Check history successor first; increment revision only for changed content. No installed head, accepted receipt or committed authority.
- **SourceSubject**: exact Rust/config/tests/model/expected-type/tool inputs and immutable snapshots. Stable and analysis compiler contexts both recorded.
- **GateEvidence**: actual exits/stops, outputs, source integrity, dependency/axiom/kernel results, controls and cumulative allocation. Investigation closure and kernel-proof acceptance are separate fields.
