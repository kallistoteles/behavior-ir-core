//! Pure LD8 state/index maintenance. Canonical records remain in the Store.
use behavior_engine::store::documents::HistoryRef;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum ParentPhase {
    Open,
    Gone,
    Abandoned,
}
impl ParentPhase {
    pub(crate) fn parse(label: &str) -> Option<Self> {
        match label {
            "Open" => Some(Self::Open),
            "Gone" => Some(Self::Gone),
            "Abandoned" => Some(Self::Abandoned),
            _ => None,
        }
    }
    pub(crate) fn label(self) -> &'static str {
        match self {
            Self::Open => "Open",
            Self::Gone => "Gone",
            Self::Abandoned => "Abandoned",
        }
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum ChildPhase {
    Active,
    Terminal,
}
impl ChildPhase {
    pub(crate) fn parse(label: &str) -> Option<Self> {
        match label {
            "Active" => Some(Self::Active),
            "Terminal" => Some(Self::Terminal),
            _ => None,
        }
    }
    pub(crate) fn label(self) -> &'static str {
        match self {
            Self::Active => "Active",
            Self::Terminal => "Terminal",
        }
    }
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Child {
    pub(crate) owner: String,
    pub(crate) phase: ChildPhase,
    pub(crate) revision: u64,
}
pub(crate) enum EstablishError {
    MissingOwner,
    Lifecycle,
}
pub(crate) struct Kernel {
    history: HistoryRef,
    parents: BTreeMap<String, ParentPhase>,
    children: BTreeMap<String, Child>,
    active: BTreeMap<String, BTreeSet<String>>,
    trusted: bool,
}
pub(crate) struct StagedFinish {
    pub(crate) history: HistoryRef,
    pub(crate) child: String,
    pub(crate) old: Child,
}
impl Kernel {
    pub(crate) fn establish(
        history: HistoryRef,
        parents: BTreeMap<String, ParentPhase>,
        children: BTreeMap<String, Child>,
    ) -> Result<Self, EstablishError> {
        let mut active = BTreeMap::new();
        for id in parents.keys() {
            active.insert(id.clone(), BTreeSet::new());
        }
        for (id, row) in &children {
            let parent = parents
                .get(&row.owner)
                .ok_or(EstablishError::MissingOwner)?;
            if row.phase == ChildPhase::Active {
                if *parent != ParentPhase::Open {
                    return Err(EstablishError::Lifecycle);
                }
                let Some(bucket) = active.get_mut(&row.owner) else {
                    return Err(EstablishError::MissingOwner);
                };
                bucket.insert(id.clone());
            }
        }
        Ok(Self {
            history,
            parents,
            children,
            active,
            trusted: true,
        })
    }
    pub(crate) fn matches(&self, history: &HistoryRef) -> bool {
        self.trusted && self.history == *history
    }
    pub(crate) fn invalidate(&mut self) {
        self.trusted = false;
    }
    pub(crate) fn rows(&self) -> (&BTreeMap<String, ParentPhase>, &BTreeMap<String, Child>) {
        (&self.parents, &self.children)
    }
    pub(crate) fn active_children(&self, parent: &str) -> Option<&BTreeSet<String>> {
        self.active.get(parent)
    }
    pub(crate) fn child(&self, child: &str) -> Option<&Child> {
        self.children.get(child)
    }
    pub(crate) fn len(&self) -> usize {
        self.parents.len() + self.children.len()
    }
    pub(crate) fn stage(&self, child: &str) -> Option<StagedFinish> {
        if !self.trusted || self.history.position == u64::MAX {
            return None;
        }
        let old = self.children.get(child)?.clone();
        let parent = self.parents.get(&old.owner)?;
        if old.phase == ChildPhase::Active && *parent != ParentPhase::Open {
            return None;
        }
        if self.active.get(&old.owner)?.contains(child) != (old.phase == ChildPhase::Active) {
            return None;
        }
        Some(StagedFinish {
            history: self.history.clone(),
            child: child.to_owned(),
            old,
        })
    }
    // The adapter checks actual commit arguments before calling this method.
    // Check every local precondition before changing any maintained structure.
    pub(crate) fn confirm(&mut self, staged: StagedFinish, after: &HistoryRef) -> bool {
        if !self.matches(&staged.history)
            || staged.history.position.checked_add(1) != Some(after.position)
            || staged.history.store != after.store
            || self.children.get(&staged.child) != Some(&staged.old)
        {
            return false;
        }
        let Some(bucket) = self.active.get(&staged.old.owner) else {
            return false;
        };
        if bucket.contains(&staged.child) != (staged.old.phase == ChildPhase::Active) {
            return false;
        }
        let revision = if staged.old.phase == ChildPhase::Active {
            staged.old.revision.checked_add(1)
        } else {
            Some(staged.old.revision)
        };
        let Some(revision) = revision else {
            return false;
        };
        // Both mutable lookups are known present, without partial mutation on failure.
        let (Some(row), Some(bucket)) = (
            self.children.get_mut(&staged.child),
            self.active.get_mut(&staged.old.owner),
        ) else {
            return false;
        };
        row.phase = ChildPhase::Terminal;
        row.revision = revision;
        bucket.remove(&staged.child);
        self.history = after.clone();
        true
    }
}
