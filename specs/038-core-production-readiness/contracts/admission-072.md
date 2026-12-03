# Actual admission ownership map —072

This is a current-source inspection and acquisition diagnosis, not P1 evidence. Native inputs are bound by `evidence/current-native-quality-019.json` and the complete source manifest in `evidence/admission-feasibility-072.json`; source content is the unchanged9c26b6 parent.

| Required owner | Actual source/entry | Finding / remaining relation |
| --- | --- | --- |
| Strict document decode and version dispatch | `wire.rs::decode_module`, `admit/mod.rs::admit` |0.4–0.8 decoder/profile/length diagnostics remain part of P1; the typed-entry experiment does not cover this caller. |
| Complete typed admission | `admit/mod.rs::admit_wire` | Profile gates, declaration errors, dependency ordering and final collected-error gate surround construction. Complete extraction fails before IR emission under the frozen limits. |
| Declarations and resolved field types | `admit/resolve.rs::declarations`, `resolve_type` | Includes reserved names, commands, enum/nominal/entity/reference metadata and accumulated diagnostics. Existing helper/model results do not prove this complete source phase. |
| Dependency DAG/cycles | `admit/graph.rs::evaluation_order` | Actual order/cycle/error construction must agree with the independent specification, including caller ordering. |
| Complete semantic constructor | `admit/typecheck.rs::build_module` | Owns typed bodies, conversions, scopes, effects, rules/invariants, constraints, reads, name table and profile-selected hashes. Isolating this entire downstream root also fails acquisition; outer profile serialization cannot be named as the sole cause. |
| Complete immutable public module | `semantic/module.rs::Module` | Private-to-crate fields retain profile, commands, enums/nominals/entities, derived bodies, invariants/global invariants, constraints/actions/reads, name table/order, locations and hash. No release-proof field exists. The schema memo is not proof authority. |
| Full observable program binding | `eval/prepared.rs::module_identity`, `invocation/replay.rs::ModuleBinding` | Complete `serialize::to_wire_json` comparisons protect metadata outside the behavior hash; these bindings are not complete source-release certification. |
| Request, read and migration admission | `invocation.rs::resolve`, `read.rs::admit_read`, `migration/admit.rs::{admit_migration,admit_migration_wire}` | Separate public paths remain required; acquiring only module admission would not close all normalization. |
| Application authority | `behavior-store/src/store/session.rs::Session::open` | Actual independently expected origin/head, replay/evidence and private status ownership are preserved; no transferable release-validity token is inferred. |

P1 must relate complete inputs and both accepted/rejected products, preserve metadata/diagnostics and bind actual source/configuration. P2–P8 and independent model closure remain required. Do not route certification through an arbitrary certificate string, a caller boolean, a behavior hash alone, or a generic legacy fallback claimed to have the narrow037 proof.
