# Output081 review: separate axes

Fresh read-only Standards and Spec reviewers inspect the bounded256MiB registered output guard, genuine red/six green controls, full source binding and preservation. Ordinary32MiB reads and all original physical/per-run limits remain unchanged.

## Standards

Reviewer `/root/output081_standards` reports no hard breach in the scoped output guard/control/custody change. Duplicated inspector logic and mixed responsibilities are possible design smells, not documented violations or proof findings. No product/source theorem follows.

## Spec

Reviewer `/root/output081_spec` identifies a P2 discrimination gap: counting the whole artifact while hashing only the first192MiB would pass the original tests. The follow-up inspects a strengthened actual large-file tail mutation and a source-framed prefix-only mutant. The mutant fails; the unchanged full-stream implementation passes all six strengthened tests. Current implementation and tested source hashes agree. The reviewer confirms the finding closed without rerunning tests or reading the full IR.

## Disposition

Standards: no scoped hard finding. Spec: one finding resolved. See `artifact081-controls001.json` and `artifact081-tail-controls002.json`. This qualifies the stated byte-bound/hash controls, not Core semantics, Aeneas translation, or product readiness.
