# Core semantics and assurance

Core describes deterministic decisions and the evidence needed to rely on them.
State, history, program guarantees and publication are distinct subjects.

## Language

**Semantic profile**:
A versioned definition of admitted Core behavior, including domains, phase order,
errors, decisions, effects, commands and normative observations.

**Semantic subject**:
The exact program, schema, policies, semantic profile and contextual information
that determine the meaning of a claim or execution.

**Program preservation**:
The claim that every covered permitted operation preserves a named property under
its stated premises. It does not claim that an operation actually occurred.

**Verified basis**:
Justified knowledge about an exact semantic subject and history coordinate that
permits a stated continuation or reuse claim.
_Avoid_: Checked flag, trusted-looking snapshot

**Transition decision**:
The exact semantic outcome of a request at its parent and context, including
applicable errors or refusals, effects and ordered command occurrences.
_Avoid_: Commit, successful delivery

**State content identity**:
An identity for the information in a state. Equal state content does not imply
the same history position or the same entity incarnation.

**History coordinate**:
An exact origin or lineage, event head and position in a named history domain.
_Avoid_: State hash

**Exact prefix**:
A contiguous claimed history from an independently accepted origin to an expected
endpoint, with each included step checked under its applicable semantics.

**Deployment coverage**:
The claim that the recorded history covers all mutations in the named deployment
interval. A mathematically valid supplied history alone does not establish it.

**Publication**:
Acceptance of a transition against its exact parent under the declared storage
and authority contract. Durability and response delivery are separate claims.

**Command occurrence**:
One position in an ordered command sequence. Equal payloads at different positions
are distinct occurrences.

**Audit materialization**:
Construction of complete observations from their retained semantic inputs under
a named reconstruction contract. A check performed during audit is not a claim
that it ran during the original transition.

**Assurance context**:
The verifier, proof, authority, trust and evidence conditions under which a claim
may be relied on. Equal semantic content does not automatically transfer assurance.
