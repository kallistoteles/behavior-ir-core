# Original Store creation and recovery

This evidence uses release candidate `42003d56d72d38ef83177634b52a956372626cd4`,
tree `919aa091db78e3a2331f121c0ccd27f77c0e8010`.

| Path | Checked property |
| --- | --- |
| In-memory first creation | Three loop bodies cover indexing the seed, comparing declared key sets, and comparing original seed versions and references. Both reference endpoints are looked up in the candidate. A single normal path installs the structurally inspected candidate, after finding that the target has no genesis. Eighteen refusal destinations cannot reach either success path. |
| In-memory retry | The existing genesis, position-zero version, revision-one version, original incoming references, and original state anchor must match. The retry returns without assigning a replacement backend. |
| Public Store creation | Seed validation precedes backend access. The only publication call receives the exact validated genesis, head, versions and references. A failed publication reaches one classification pass. Only a different structurally complete genesis can replace the primary error with a creation conflict. An acknowledgement requires a subsequent published genesis read. |
| Recovery and private validity | Recovery checks the observed initialization, original genesis and Store identity, and the original published products. The private validity cache starts empty. Installing a certificate requires equality of the complete original head and binds position zero, the Store identity, schema, program and validated seed facts. |
| Structural open | All five normal outcomes are checked. Successful open returns the same Store that passed structural inspection. |

The checks use the frozen release compiler's intermediate representation.
They cover normal control flow and named Rust library, collection, and
Store call contracts. Ten guard controls were rejected. A fresh run passed
all 21 creation-contract and 28 Journal-backend tests, including a retry after
advancing history, refusal of incomplete initial material, and
acknowledgement loss.

[Evidence archive](evidence/release-store-creation/store-creation-evidence.tar.xz) · [Checks and checksums](evidence/release-store-creation/store-creation-evidence.json)

Extract the archive and run `python3 -B native-writer/verify_memory_creation.py`
and `python3 -B native-writer/verify_store_creation.py`. The archive contains the
replay outputs, source bindings and test receipts. Each verifier also accepts
the complete compiler output through `--extract`, checks its identity and
reconstructs the selected functions. For the structural-open extract, add
`--open` to the memory verifier.

The internal structural inspection and seed validation bodies remain named
dependencies of these checks. Whole P1–P8 correspondence and deployment
qualification remain open. [Production release decision](release-candidate.md)
