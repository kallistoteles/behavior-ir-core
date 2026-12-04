# Publication081 review: separate axes

Scope: the081 isolated publisher/pack/tree measurement and tests, compared with exact079 predecessors; research parent03fd11e, active user HEAD5cb79c3. Fresh independent reviewers use exact guarded reads only, without operational Git/build/test/publication actions or writes.

## Standards

Reviewer `/root/publication081_standards` initially identifies missing unit coverage for the newly added opaque-index copy path. Tests are added before the replacement helpers: the retained before-test includes four cases, and two fail because `copy_opaque_index` and `push_snapshot` do not yet exist. After implementation all four pass; current source/tests match the retained tested bytes.

Focused controls establish successful byte preservation and refusal before destination creation for oversized or wrong-hash inputs. The copied index is capped15MiB within16MiB preparation growth, streamed in64KiB blocks and identity-checked afterward. The reviewer confirms the narrow finding resolved and reports no remaining scoped standard breach or actionable smell. Existing079 logic is not retrospectively reclassified as new code.

## Spec

Reviewer `/root/publication081_spec` finds the parent/active-HEAD distinction, owned update set, historical blob retention, source/closure checks, resource forecasts and pre-install512KiB pack cap consistent. Two residual risks prompt repairs: the original generic40MiB copy bound could exceed16MiB preparation growth, and remote checking followed by an ordinary push has a race.

The follow-up verifies the new15MiB copy bound and explicit expected-old remote lease. A simulated concurrent peer is preserved; successful publication is separately exercised. Before actual push, the created commit's parent and measured tree are checked. Fresh work/ALT consistently use `research-publication081002`; prepared001 remains retained without staging, commit or push. The reviewer reports no remaining scoped Spec findings.

## Disposition

Standards: the one initial coverage finding is resolved. Spec: both residual risks are addressed. Complete controls and source snapshots are retained in `/var/tmp/behavior-ir-core036-v2/w039/publication081-controls001` and `publication081-controls002`. Source review does not itself execute publication, establish remote state, or grant production-readiness authority; the actual publisher receipts remain decisive.
