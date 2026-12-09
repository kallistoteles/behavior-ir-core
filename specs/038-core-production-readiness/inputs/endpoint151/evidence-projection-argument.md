# The checked evidence projection

For the pinned source, take any action's `read_facts` value for which `BundleEvidence::from_json` succeeds. The action candidate only needs validation of this claim. The staged call returns the same evidence error before the existing candidate identity check.

The old Verify call translated the checked value to JSON, omitted absent sections and removed `result_hash` from each query. The resulting product has a closed Core Facts shape:

| Section | Required field and uniqueness check already made in Verify |
| --- | --- |
| Existence and identities | String entity and ID with the required boolean. Strictly increasing entity and ID pairs. |
| References | String target identity and an incoming array of string entity, ID and field. Strictly increasing target pairs and edge triples. |
| Queries | String instance, definition and entity, with closed captures and member arrays. Unique instance and member IDs follow from strict ordering. Verify also checks capture order and the actual member digest. |
| Fields | String entity, ID and field with a present JSON value, including explicit null. Strictly increasing identity and field triples. |
| Universe | The evidence shape excludes this field. The Core parser accepts an absent universe. |

For each present section the typed serializer supplies exactly the mandatory fields and their original JSON types. Removing the query hash leaves the exact query keys that the Core parser expects. It accepts absent arrays as empty. In the actual Core parser the remaining errors are wrong keys and types, missing values or duplicate insertions. The prior checks rule those out before the checked type is constructed. Strict ordering implies pairwise uniqueness under the same string and tuple comparisons used by Core's maps and sets. The boolean and JSON values have already been checked and the serializer contains no custom branch that could change the projected fields or reject a checked value under the pinned dependency representation.

Therefore the old projection would succeed after this check. Since the action caller discarded the resulting `Facts`, the staged caller retains the full evidence check and stops allocating that projection. The original projection remains in the test module, where the producer fixtures compare its exact output against the independently captured record facts. The retained Core library used by the source probe binds `facts.rs` and `canonical.rs` to the exact candidate file hashes. New definitions of evidence or Facts need the argument rerun against their actual source. [Exact staged source](../../evidence/endpoint151/evidence-projection-source.json) · [Native source probe](../../evidence/endpoint151/bundle-projection-probe.json)
