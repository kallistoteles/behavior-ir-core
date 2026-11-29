#![allow(clippy::redundant_closure)]
//! Normalization and confirmation at the original-Core boundary.
//! Canonical payloads/metadata stay in Store; only typed indexes remain resident.
use crate::{
    capture::CommitCall,
    error::{Result, StudyError, library},
    reference::Parent,
};
mod kernel;
use behavior_engine::store::documents::{EntityKey, EntityVersion, HistoryRef};
use kernel::{Child, ChildPhase, EstablishError, Kernel, ParentPhase, StagedFinish};
use serde_json::{Map, Value};
use std::collections::BTreeMap;

pub(crate) struct Views {
    kernel: Kernel,
}
pub(crate) struct FinishDelta {
    staged: StagedFinish,
}

fn text(v: &Value, key: &str) -> Result<String> {
    v[key]
        .as_str()
        .map(|value| value.to_owned())
        .ok_or(StudyError::Prerequisite("TypedViewField"))
}
fn child_entity_value(id: &str, owner: &str, phase: &str) -> Value {
    let mut fields = Map::new();
    fields.insert("id".to_owned(), Value::String(id.to_owned()));
    fields.insert("owner".to_owned(), Value::String(owner.to_owned()));
    fields.insert("phase".to_owned(), Value::String(phase.to_owned()));
    Value::Object(fields)
}
impl Views {
    pub(crate) fn seed(parent: &Parent) -> Result<Self> {
        let history = parent
            .store
            .current_history()
            .map_err(|failure| library(failure))?;
        let versions = parent
            .store
            .research035_versions(&parent.module, &history)
            .map_err(|failure| library(failure))?;
        Self::from_versions(history, &versions)
    }
    fn from_versions(
        history: HistoryRef,
        versions: &BTreeMap<EntityKey, EntityVersion>,
    ) -> Result<Self> {
        let mut parents = BTreeMap::new();
        let mut children = BTreeMap::new();
        for (key, version) in versions {
            if key.id != text(&version.value, "id")? || key.entity != version.entity {
                return Err(StudyError::Prerequisite("ViewIdentity"));
            }
            match key.entity.as_str() {
                "Parent" => {
                    let phase = ParentPhase::parse(&text(&version.value, "phase")?)
                        .ok_or(StudyError::Prerequisite("ViewParentPhase"))?;
                    parents.insert(key.id.clone(), phase);
                }
                "Child" => {
                    let owner = text(&version.value, "owner")?;
                    let phase = ChildPhase::parse(&text(&version.value, "phase")?)
                        .ok_or(StudyError::Prerequisite("ViewChildPhase"))?;
                    children.insert(
                        key.id.clone(),
                        Child {
                            owner,
                            phase,
                            revision: version.revision,
                        },
                    );
                }
                _ => return Err(StudyError::Prerequisite("UnknownViewEntity")),
            }
        }
        let kernel = Kernel::establish(history, parents, children).map_err(|error| {
            StudyError::Prerequisite(match error {
                EstablishError::MissingOwner => "ViewMissingOwner",
                EstablishError::Lifecycle => "ViewLifecycleViolation",
            })
        })?;
        Ok(Self { kernel })
    }
    pub(crate) fn matches(&self, history: &HistoryRef) -> bool {
        self.kernel.matches(history)
    }
    pub(crate) fn invalidate(&mut self) {
        self.kernel.invalidate();
    }
    pub(crate) fn active_children(&self, parent: &str) -> Option<Value> {
        let mut values = Vec::new();
        for id in self.kernel.active_children(parent)? {
            values.push(Value::String(id.clone()));
        }
        Some(Value::Array(values))
    }
    pub(crate) fn projection_equal(
        &self,
        canonical: &BTreeMap<EntityKey, EntityVersion>,
        history: &HistoryRef,
    ) -> bool {
        if !self.matches(history) {
            return false;
        }
        match Self::from_versions(history.clone(), canonical) {
            Ok(rebuilt) => {
                self.kernel.rows() == rebuilt.kernel.rows()
                    && self.kernel.rows().0.keys().all(|id| {
                        self.kernel.active_children(id) == rebuilt.kernel.active_children(id)
                    })
            }
            Err(_) => false,
        }
    }
    pub(crate) fn owner(&self, child: &str) -> Option<&str> {
        self.kernel.child(child).map(|row| row.owner.as_str())
    }
    pub(crate) fn len(&self) -> usize {
        self.kernel.len()
    }
    pub(crate) fn materialize(&self) -> Value {
        let (parent_rows, child_rows) = self.kernel.rows();
        let mut parents = Map::new();
        for (id, phase) in parent_rows {
            parents.insert(id.clone(), Value::String(phase.label().to_owned()));
        }
        let mut children = Map::new();
        for (id, row) in child_rows {
            let mut fields = Map::new();
            fields.insert(
                "phase".to_owned(),
                Value::String(row.phase.label().to_owned()),
            );
            fields.insert("owner".to_owned(), Value::String(row.owner.clone()));
            children.insert(id.clone(), Value::Object(fields));
        }
        let mut state = Map::new();
        state.insert("parents".to_owned(), Value::Object(parents));
        state.insert("children".to_owned(), Value::Object(children));
        Value::Object(state)
    }
    pub(crate) fn stage(&self, child: &str) -> Option<FinishDelta> {
        Some(FinishDelta {
            staged: self.kernel.stage(child)?,
        })
    }
    /// Actual Core acceptance precedes this call. Rejection only invalidates reuse.
    pub(crate) fn apply(
        &mut self,
        delta: FinishDelta,
        call: &CommitCall,
        after: &HistoryRef,
    ) -> bool {
        let staged = &delta.staged;
        let key = EntityKey {
            entity: "Child".into(),
            id: staged.child.clone(),
        };
        if !self.matches(&staged.history)
            || staged.history.position.checked_add(1) != Some(after.position)
            || after.store != staged.history.store
            || call.expected_last_record != staged.history.record
            || call.new_head.last_record != after.record
            || call.new_head.state_ref.position != after.position
            || call.new_head.state_ref.state != after.state
            || !call.removals.is_empty()
            || !call.ref_changes.is_empty()
            || !call.record.created.is_empty()
            || !call.record.removed.is_empty()
        {
            return false;
        }
        if staged.old.phase == ChildPhase::Terminal {
            if !call.versions.is_empty() {
                return false;
            }
        } else {
            if call.versions.len() != 1 {
                return false;
            }
            let version = &call.versions[0];
            if version.key() != key
                || version.value != child_entity_value(&staged.child, &staged.old.owner, "Terminal")
                || Some(version.revision) != staged.old.revision.checked_add(1)
                || version.created_at != after.position
            {
                return false;
            }
        }
        self.kernel.confirm(delta.staged, after)
    }
}

#[cfg(test)]
mod extraction_refinement_tests {
    use super::*;
    use crate::{error::LibraryResult, observation, reference};
    use serde_json::json;

    #[test]
    fn mismatched_receipts_never_install_a_staged_child() -> Result<()> {
        for fault in 0..5 {
            let mut parent = reference::parent("growth-D1")?;
            let mut views = Views::seed(&parent)?;
            let before = parent.store.current_history().map_library()?;
            let state = views.materialize();
            let delta = views
                .stage("c0000")
                .ok_or(StudyError::Prerequisite("MissingTestDelta"))?;
            reference::step(
                &mut parent.store,
                &parent.module,
                &parent.analysis,
                &reference::request("finish"),
            )?;
            let after = parent.store.current_history().map_library()?;
            let actual = parent
                .store
                .backend()
                .last_call()
                .ok_or(StudyError::Prerequisite("MissingTestCommit"))?;
            let mut bad = actual.clone();
            match fault {
                0 => bad.expected_last_record.push('x'),
                1 => bad.new_head.last_record.push('x'),
                2 => bad.versions[0].revision += 1,
                3 => bad.versions[0].value["owner"] = json!("wrong-owner"),
                _ => bad.versions.push(bad.versions[0].clone()),
            }
            assert!(!views.apply(delta, &bad, &after));
            assert!(views.matches(&before));
            observation::compare(&state, &views.materialize())?;
            let delta = views
                .stage("c0000")
                .ok_or(StudyError::Prerequisite("MissingRestagedDelta"))?;
            assert!(views.apply(delta, actual, &after));
        }
        Ok(())
    }

    #[test]
    fn views_match_original_seed_changed_and_unchanged_finish() -> Result<()> {
        let mut parent = reference::parent("growth-D1")?;
        let mut views = Views::seed(&parent)?;
        observation::compare(
            &views.materialize(),
            &reference::state_facts(&parent.store, &parent.module)?,
        )?;
        for _ in 0..2 {
            let delta = views
                .stage("c0000")
                .ok_or(StudyError::Prerequisite("MissingTestDelta"))?;
            let expected = reference::step(
                &mut parent.store,
                &parent.module,
                &parent.analysis,
                &reference::request("finish"),
            )?;
            let after = parent.store.current_history().map_library()?;
            let call = parent
                .store
                .backend()
                .last_call()
                .ok_or(StudyError::Prerequisite("MissingTestCommit"))?;
            assert!(views.apply(delta, call, &after));
            observation::compare(&views.materialize(), &expected["post_state"])?;
            assert!(
                views.projection_equal(
                    &parent
                        .store
                        .research035_versions(&parent.module, &after)
                        .map_library()?,
                    &after,
                )
            );
            assert_eq!(views.active_children("p0000"), Some(json!([])));
        }
        Ok(())
    }
    #[test]
    fn canonical_revision_and_membership_remain_part_of_the_view_audit() -> Result<()> {
        let parent = reference::parent("growth-D1")?;
        let views = Views::seed(&parent)?;
        let history = parent.store.current_history().map_library()?;
        let canonical = parent
            .store
            .research035_versions(&parent.module, &history)
            .map_library()?;
        assert!(views.projection_equal(&canonical, &history));
        let key = EntityKey {
            entity: "Child".into(),
            id: "c0000".into(),
        };
        let mut wrong_revision = canonical.clone();
        wrong_revision
            .get_mut(&key)
            .ok_or(StudyError::Prerequisite("MissingAuditChild"))?
            .revision += 1;
        assert!(!views.projection_equal(&wrong_revision, &history));
        let mut missing = canonical.clone();
        missing.remove(&key);
        assert!(!views.projection_equal(&missing, &history));
        let mut another_event = history.clone();
        another_event.position += 1;
        assert!(!views.projection_equal(&canonical, &another_event));
        Ok(())
    }

    #[test]
    fn typed_establishment_preserves_missing_owner_and_lifecycle_errors() -> Result<()> {
        let parent = reference::parent("growth-D1")?;
        let history = parent.store.current_history().map_library()?;
        let canonical = parent
            .store
            .research035_versions(&parent.module, &history)
            .map_library()?;
        let key = EntityKey {
            entity: "Parent".into(),
            id: "p0000".into(),
        };
        let mut missing_owner = canonical.clone();
        missing_owner.remove(&key);
        assert!(matches!(
            Views::from_versions(history.clone(), &missing_owner),
            Err(StudyError::Prerequisite("ViewMissingOwner"))
        ));
        let mut non_open = canonical.clone();
        non_open
            .get_mut(&key)
            .ok_or(StudyError::Prerequisite("MissingAuditParent"))?
            .value["phase"] = json!("Gone");
        assert!(matches!(
            Views::from_versions(history, &non_open),
            Err(StudyError::Prerequisite("ViewLifecycleViolation"))
        ));
        Ok(())
    }
}
