//! Cooperating Linux/local-filesystem journal. The host supplies an existing,
//! private, durably established directory and keeps its ancestry and contents
//! exclusive to this adapter. File locks, atomic same-directory rename and
//! honest file/directory sync are physical premises, not proven device behavior.
//! Each accepted creation/transition has one immutable publication file. Cached
//! indexes are rebuilt on open and extended from newly published events.
use crate::documents::{EntityKey, EntityVersion, Genesis, Head, RefChange, TransitionRecord};
use crate::memory::CommitRecord;
use crate::store::HashedTransition;
use crate::{Backend, BackendError, CasOutcome, InMemoryBackend, RefEdge};
use serde::{Deserialize, Serialize};
use std::fs::{File, OpenOptions};
use std::io::{Read, Write};
use std::os::unix::fs::{OpenOptionsExt, PermissionsExt};
use std::path::{Path, PathBuf};
use std::sync::Mutex;
use std::sync::atomic::{AtomicU64, Ordering};

#[cfg(feature = "journal-sqlite")]
mod wal;

enum Format {
    Files,
    #[cfg(feature = "journal-sqlite")]
    Wal,
}

const WAL_DATABASE: &str = "journal.sqlite3";
const MAX_ENTRY_BYTES: u64 = 32 * 1024 * 1024;
const O_NOFOLLOW: i32 = 0o400000;
static NEXT: AtomicU64 = AtomicU64::new(0);

#[derive(Serialize, Deserialize)]
#[serde(tag = "format", deny_unknown_fields)]
enum Entry<Record> {
    #[serde(rename = "behavior.journal.creation.v1")]
    Creation {
        genesis: Box<Genesis>,
        head: Head,
        seed: Vec<EntityVersion>,
        refs: Vec<RefChange>,
    },
    #[serde(rename = "behavior.journal.transition.v1")]
    Transition { record: Record, head: Head },
}

/// A resident cache is advisory. Only locked, synchronized journal publication
/// accepts a write. This backend does not establish Behavior validity; use Store
/// and independently expected Session establishment for semantic assurance.
pub struct JournalBackend {
    root: PathBuf,
    directory: File,
    cache: Mutex<InMemoryBackend>,
    #[cfg(feature = "journal-sqlite")]
    wal: Option<Mutex<wal::Wal>>,
}
fn error(value: impl std::fmt::Display) -> BackendError {
    BackendError(value.to_string())
}
fn boundary(_stage: &str, _filename: &str) -> Result<(), BackendError> {
    #[cfg(test)]
    if std::env::var("BEHAVIOR_JOURNAL_TEST_STAGE").ok().as_deref() == Some(_stage) {
        let publication = if _filename.starts_with("operation-") {
            "operation"
        } else {
            "transition"
        };
        if std::env::var("BEHAVIOR_JOURNAL_TEST_PUBLICATION")
            .ok()
            .is_some_and(|target| target != publication)
        {
            return Ok(());
        }
        match std::env::var("BEHAVIOR_JOURNAL_TEST_ACTION")
            .ok()
            .as_deref()
        {
            Some("exit") => std::process::exit(86),
            Some("error") => return Err(error(format!("injected journal failure: {_stage}"))),
            _ => {}
        }
    }
    Ok(())
}
fn name(position: u64) -> String {
    format!("journal-{position:020}.json")
}
fn removals(record: &TransitionRecord) -> Vec<EntityKey> {
    record
        .removed
        .iter()
        .map(|r| EntityKey {
            entity: r.entity.clone(),
            id: r.id.clone(),
        })
        .collect()
}
// The store supplies the exact canonical record and checks its eligibility
// one level below the root. Serialize the same envelope with a small placeholder
// to preserve its actual field order and check the remaining reader premises.
fn transition_text(record: &str, head: &Head) -> Result<Option<String>, BackendError> {
    let envelope = serde_json::to_value(Entry::Transition {
        record: (),
        head: head.clone(),
    })
    .map_err(error)?;
    let Some(fields) = envelope
        .as_object()
        .filter(|fields| fields.get("record").is_some_and(serde_json::Value::is_null))
    else {
        return Ok(None);
    };
    if !behavior_core::canonical::reusable_strict_value_inside(&envelope, 0) {
        return Ok(None);
    }
    let mut text = String::with_capacity(record.len().saturating_add(2048));
    text.push('{');
    for (index, (key, value)) in fields.iter().enumerate() {
        if index != 0 {
            text.push(',');
        }
        text.push_str(&serde_json::to_string(key).map_err(error)?);
        text.push(':');
        if key == "record" {
            text.push_str(record);
        } else {
            text.push_str(&serde_json::to_string(value).map_err(error)?);
        }
    }
    text.push('}');
    Ok(Some(text))
}

fn versions(record: &TransitionRecord) -> Vec<EntityVersion> {
    record
        .new_versions
        .iter()
        .chain(&record.created)
        .cloned()
        .collect()
}
impl JournalBackend {
    /// Opens only a preexisting absolute private directory. Root/ancestor
    /// durability must already be established by the deployment host. Never
    /// replace/remove this directory or its lock inode while handles are live.
    pub fn open(root: &Path) -> Result<Self, BackendError> {
        Self::open_as(root, Format::Files)
    }

    /// Open an owned SQLite WAL journal. The host supplies a preexisting,
    /// already durable, private local root and keeps its ancestry and lock
    /// inode exclusive. This format is selected explicitly for an empty root.
    #[cfg(feature = "journal-sqlite")]
    pub fn open_wal(root: &Path) -> Result<Self, BackendError> {
        Self::open_as(root, Format::Wal)
    }

    fn open_as(root: &Path, format: Format) -> Result<Self, BackendError> {
        if !root.is_absolute() {
            return Err(error("journal root must be absolute"));
        }
        let mut prefix = PathBuf::new();
        for component in root.components() {
            if matches!(component, std::path::Component::ParentDir) {
                return Err(error("journal root may not contain parent traversal"));
            }
            prefix.push(component);
            let metadata = std::fs::symlink_metadata(&prefix).map_err(error)?;
            if !metadata.is_dir() || metadata.file_type().is_symlink() {
                return Err(error("journal ancestry must contain real directories"));
            }
        }
        let metadata = std::fs::symlink_metadata(root).map_err(error)?;
        if metadata.permissions().mode() & 0o077 != 0 {
            return Err(error("journal root must exclude group/other access"));
        }
        let backend = Self {
            root: root.into(),
            directory: File::open(root).map_err(error)?,
            cache: Mutex::new(InMemoryBackend::new()),
            #[cfg(feature = "journal-sqlite")]
            wal: None,
        };
        #[cfg(not(feature = "journal-sqlite"))]
        let _ = format;
        #[cfg(feature = "journal-sqlite")]
        let backend = if matches!(format, Format::Wal) {
            let _lock = backend.lock()?;
            let storage = wal::Wal::open(&backend.root, &backend.directory)?;
            Self {
                wal: Some(Mutex::new(storage)),
                ..backend
            }
        } else {
            backend
        };
        backend.with_cache(|cache| {
            let mut positions = std::collections::BTreeSet::new();
            let mut has_operation = false;
            backend.visit_names(|filename| {
                if filename == "writer.lock" {
                    return Ok(());
                }
                if let Some(id) = filename
                    .strip_prefix("operation-")
                    .and_then(|s| s.strip_suffix(".json"))
                {
                    crate::recovery::validate_id(id)?;
                    has_operation = true;
                    return Ok(());
                }
                if filename.starts_with("journal-stage-") && filename.ends_with(".tmp") {
                    // Private staging is never authoritative.
                    return Ok(());
                }
                let position = filename
                    .strip_prefix("journal-")
                    .and_then(|s| s.strip_suffix(".json"))
                    .and_then(|s| s.parse::<u64>().ok())
                    .filter(|p| name(*p) == filename)
                    .ok_or_else(|| error("unexpected journal directory entry"))?;
                positions.insert(position);
                Ok(())
            })?;
            let count = u64::try_from(positions.len()).map_err(error)?;
            if has_operation && count == 0 {
                return Err(error("retained operation has no published genesis"));
            }
            if positions.iter().copied().ne(0..count) {
                return Err(error("journal publication sequence has a gap"));
            }
            if let Some(head) = cache.head()?
                && head.state_ref.position.checked_add(1) != Some(count)
            {
                return Err(error("journal inventory differs from reconstructed head"));
            }
            Ok(())
        })?;
        Ok(backend)
    }
    fn visit_names(
        &self,
        mut visit: impl FnMut(&str) -> Result<(), BackendError>,
    ) -> Result<(), BackendError> {
        #[cfg(feature = "journal-sqlite")]
        if let Some(wal) = &self.wal {
            return wal.lock().map_err(error)?.visit_names(visit);
        }
        for entry in std::fs::read_dir(&self.root).map_err(error)? {
            let name = entry.map_err(error)?.file_name();
            visit(
                name.to_str()
                    .ok_or_else(|| error("invalid journal filename"))?,
            )?;
        }
        Ok(())
    }

    fn check_format(&self) -> Result<(), BackendError> {
        #[cfg(feature = "journal-sqlite")]
        let wal = self.wal.is_some();
        #[cfg(not(feature = "journal-sqlite"))]
        let wal = false;
        let other = if wal {
            self.root.join(name(0))
        } else {
            self.root.join(WAL_DATABASE)
        };
        match std::fs::symlink_metadata(other) {
            Ok(_) => Err(error("journal directory has another storage format")),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(()),
            Err(e) => Err(error(e)),
        }
    }

    fn lock(&self) -> Result<File, BackendError> {
        let file = OpenOptions::new()
            .read(true)
            .write(true)
            .create(true)
            .truncate(false)
            .mode(0o600)
            .custom_flags(O_NOFOLLOW)
            .open(self.root.join("writer.lock"))
            .map_err(error)?;
        if !file.metadata().map_err(error)?.is_file() {
            return Err(error("journal lock is not a regular file"));
        }
        file.lock().map_err(error)?;
        Ok(file)
    }
    fn read_entry(
        &self,
        position: u64,
    ) -> Result<Option<Entry<Box<TransitionRecord>>>, BackendError> {
        self.read_document(&name(position))
    }
    fn read_document<T: serde::de::DeserializeOwned>(
        &self,
        filename: &str,
    ) -> Result<Option<T>, BackendError> {
        #[cfg(feature = "journal-sqlite")]
        if let Some(wal) = &self.wal {
            let Some(bytes) = wal.lock().map_err(error)?.read(filename)? else {
                return Ok(None);
            };
            let text = std::str::from_utf8(&bytes).map_err(error)?;
            let entry = behavior_core::canonical::decode_closed(text).map_err(error)?;
            wal::Wal::finish_visible_write(&self.root, &self.directory)?;
            return Ok(Some(entry));
        }
        let file = match OpenOptions::new()
            .read(true)
            .custom_flags(O_NOFOLLOW)
            .open(self.root.join(filename))
        {
            Ok(file) => file,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(None),
            Err(e) => return Err(error(e)),
        };
        if !file.metadata().map_err(error)?.is_file() {
            return Err(error("journal publication is not a regular file"));
        }
        let mut bytes = Vec::new();
        (&file)
            .take(MAX_ENTRY_BYTES + 1)
            .read_to_end(&mut bytes)
            .map_err(error)?;
        if bytes.len() as u64 > MAX_ENTRY_BYTES {
            return Err(error("journal entry exceeds 32MiB"));
        }
        let text = std::str::from_utf8(&bytes).map_err(error)?;
        let entry = behavior_core::canonical::decode_closed(text).map_err(error)?;
        // A reader may encounter another writer's uncertain rename. Complete
        // its persistence barrier before treating the publication as accepted.
        file.sync_all().map_err(error)?;
        self.directory.sync_all().map_err(error)?;
        Ok(Some(entry))
    }
    fn refresh(&self, cache: &mut InMemoryBackend) -> Result<(), BackendError> {
        if cache.head()?.is_none() {
            match self.read_entry(0)? {
                Some(Entry::Creation {
                    genesis,
                    head,
                    seed,
                    refs,
                }) => {
                    cache.create(&genesis, &head, &seed, &refs)?;
                }
                Some(_) => return Err(error("position zero is not a creation")),
                None => return Ok(()),
            }
        }
        loop {
            let parent = cache.head()?.ok_or_else(|| error("missing cached head"))?;
            let next = parent
                .state_ref
                .position
                .checked_add(1)
                .ok_or_else(|| error("journal position overflow"))?;
            match self.read_entry(next)? {
                Some(Entry::Transition { record, head }) => {
                    if cache.commit(
                        &parent.last_record,
                        &versions(&record),
                        &removals(&record),
                        &record.ref_changes,
                        &record,
                        &head,
                    )? != CasOutcome::Applied
                    {
                        return Err(error("journal event does not extend its parent"));
                    }
                }
                Some(_) => return Err(error("creation appears after position zero")),
                None => return Ok(()),
            }
        }
    }
    fn with_cache<T>(
        &self,
        f: impl FnOnce(&mut InMemoryBackend) -> Result<T, BackendError>,
    ) -> Result<T, BackendError> {
        let mut cache = self.cache.lock().map_err(error)?;
        let _lock = self.lock()?;
        self.check_format()?;
        let result = self.refresh(&mut cache).and_then(|()| f(&mut cache));
        if result.is_err() {
            *cache = InMemoryBackend::new();
        }
        result
    }
    #[allow(clippy::too_many_arguments)]
    fn commit_record(
        &self,
        expected: &str,
        versions: &[EntityVersion],
        removals: &[EntityKey],
        refs: &[RefChange],
        input: CommitRecord<'_>,
        head: &Head,
    ) -> Result<CasOutcome, BackendError> {
        self.with_cache(|cache| {
            cache.commit_with_publication(expected, versions, removals, refs, input, head, || {
                self.publish_transition(input, head)?;
                #[cfg(feature = "validation-work")]
                behavior_core::eval::work::note(|w| w.backend_commits += 1);
                Ok(())
            })
        })
    }
    fn publish_transition(&self, input: CommitRecord<'_>, head: &Head) -> Result<(), BackendError> {
        let filename = name(input.record().position);
        if let CommitRecord::Hashed(record) = input
            && let Some(text) = record.journal_text()
            && let Some(bytes) = transition_text(text, head)?
        {
            return self.publish_bytes(&filename, &bytes, || Ok(()));
        }
        self.publish_document(
            &filename,
            &Entry::Transition {
                record: input.record(),
                head: head.clone(),
            },
        )
    }
    fn publish_document<T: Serialize>(
        &self,
        filename: &str,
        entry: &T,
    ) -> Result<(), BackendError> {
        let value = serde_json::to_value(entry).map_err(error)?;
        let bytes = behavior_core::canonical::to_canonical_string(&value).map_err(error)?;
        self.publish_bytes(filename, &bytes, || {
            // Check the original reader's compatibility after the size and
            // destination checks and before staging anything.
            drop(behavior_core::canonical::strict_value(value).map_err(error)?);
            Ok(())
        })
    }

    fn publish_bytes(
        &self,
        filename: &str,
        bytes: &str,
        validate_reader: impl FnOnce() -> Result<(), BackendError>,
    ) -> Result<(), BackendError> {
        if bytes.len() as u64 > MAX_ENTRY_BYTES {
            return Err(error("journal entry exceeds 32MiB"));
        }
        #[cfg(feature = "journal-sqlite")]
        if let Some(wal) = &self.wal {
            let mut wal = wal.lock().map_err(error)?;
            if wal.contains(filename)? {
                return Err(error("journal publication already exists"));
            }
            validate_reader()?;
            return wal.publish(filename, bytes.as_bytes());
        }
        let destination = self.root.join(filename);
        match std::fs::symlink_metadata(&destination) {
            Ok(_) => return Err(error("journal publication already exists")),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => {}
            Err(e) => return Err(error(e)),
        }
        validate_reader()?;
        let temp = self.root.join(format!(
            "journal-stage-{}-{}.tmp",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        boundary("before-staging", filename)?;
        let save = || -> Result<(), BackendError> {
            let mut file = OpenOptions::new()
                .write(true)
                .create_new(true)
                .mode(0o600)
                .custom_flags(O_NOFOLLOW)
                .open(&temp)
                .map_err(error)?;
            boundary("after-temp-create", filename)?;
            let split = bytes.len() / 2;
            file.write_all(&bytes.as_bytes()[..split]).map_err(error)?;
            boundary("after-partial-write", filename)?;
            file.write_all(&bytes.as_bytes()[split..]).map_err(error)?;
            boundary("after-complete-write", filename)?;
            file.sync_all().map_err(error)?;
            boundary("after-file-sync", filename)?;
            boundary("before-rename", filename)?;
            std::fs::rename(&temp, &destination).map_err(error)?;
            boundary("after-rename", filename)?;
            boundary("before-directory-sync", filename)?;
            self.directory.sync_all().map_err(error)?;
            boundary("after-directory-sync", filename)
        };
        let result = save();
        if result.is_err() {
            let _ = std::fs::remove_file(&temp);
        }
        result
    }
}
macro_rules! reads {
    ($(fn $method:ident(&self $(,$arg:ident:$ty:ty)*) -> $ret:ty;)*) => {
        $(fn $method(&self $(,$arg:$ty)*) -> $ret {
            self.with_cache(|cache| cache.$method($($arg),*))
        })*
    };
}
impl crate::recovery::RecoveryBackend for JournalBackend {
    fn save_operation(
        &self,
        id: &str,
        record: &crate::recovery::RecoveryRecord,
    ) -> Result<(), BackendError> {
        crate::recovery::validate_id(id)?;
        self.with_cache(|cache| {
            if cache.genesis()?.is_none() {
                return Err(error("journal is not created"));
            }
            let filename = format!("operation-{id}.json");
            match self.read_document::<crate::recovery::RecoveryRecord>(&filename)? {
                Some(original) if original == *record => Ok(()),
                Some(_) => Err(error(
                    "recovery operation ID already names another original",
                )),
                None => self.publish_document(&filename, record),
            }
        })
    }
    fn load_operation(
        &self,
        id: &str,
    ) -> Result<Option<crate::recovery::RecoveryRecord>, BackendError> {
        crate::recovery::validate_id(id)?;
        self.with_cache(|_| self.read_document(&format!("operation-{id}.json")))
    }
}
impl crate::recovery::MigrationRecoveryBackend for JournalBackend {
    fn save_migration_operation(
        &self,
        id: &str,
        record: &crate::recovery::MigrationRecoveryRecord,
    ) -> Result<(), BackendError> {
        crate::recovery::validate_id(id)?;
        self.with_cache(|cache| {
            if cache.genesis()?.is_none() {
                return Err(error("journal is not created"));
            }
            let filename = format!("operation-{id}.json");
            match self.read_document::<crate::recovery::MigrationRecoveryRecord>(&filename)? {
                Some(original) if original == *record => Ok(()),
                Some(_) => Err(error(
                    "recovery operation ID already names another original",
                )),
                None => self.publish_document(&filename, record),
            }
        })
    }
    fn load_migration_operation(
        &self,
        id: &str,
    ) -> Result<Option<crate::recovery::MigrationRecoveryRecord>, BackendError> {
        crate::recovery::validate_id(id)?;
        self.with_cache(|_| self.read_document(&format!("operation-{id}.json")))
    }
}
impl Backend for JournalBackend {
    reads! {
        fn genesis(&self)->Result<Option<Genesis>,BackendError>;
        fn head(&self)->Result<Option<Head>,BackendError>;
        fn version_at(&self,k:&EntityKey,p:u64)->Result<Option<EntityVersion>,BackendError>;
        fn version(&self,k:&EntityKey,r:u64)->Result<Option<EntityVersion>,BackendError>;
        fn record(&self,p:u64)->Result<Option<TransitionRecord>,BackendError>;
        fn record_shared(&self,p:u64)->Result<Option<std::sync::Arc<TransitionRecord>>,BackendError>;
        fn removed_at(&self,k:&EntityKey)->Result<Option<u64>,BackendError>;
        fn incoming_at(&self,k:&EntityKey,p:u64)->Result<Vec<RefEdge>,BackendError>;
        fn keys_at(&self,t:&str,p:u64)->Result<Vec<EntityKey>,BackendError>;
        fn keys_by_field_at(&self,t:&str,f:&str,v:&serde_json::Value,p:u64)->Result<Option<Vec<EntityKey>>,BackendError>;
    }
    fn create(
        &mut self,
        genesis: &Genesis,
        head: &Head,
        seed: &[EntityVersion],
        refs: &[RefChange],
    ) -> Result<(), BackendError> {
        self.with_cache(|cache| {
            let existed = cache.genesis()?.is_some();
            cache.create(genesis, head, seed, refs)?;
            if !existed {
                self.publish_document(
                    &name(0),
                    &Entry::<&TransitionRecord>::Creation {
                        genesis: Box::new(genesis.clone()),
                        head: head.clone(),
                        seed: seed.to_vec(),
                        refs: refs.to_vec(),
                    },
                )?;
            }
            Ok(())
        })
    }
    fn commit(
        &mut self,
        expected: &str,
        versions: &[EntityVersion],
        removals: &[EntityKey],
        refs: &[RefChange],
        record: &TransitionRecord,
        head: &Head,
    ) -> Result<CasOutcome, BackendError> {
        self.commit_record(
            expected,
            versions,
            removals,
            refs,
            CommitRecord::Borrowed(record),
            head,
        )
    }
    fn commit_hashed(
        &mut self,
        expected: &str,
        versions: &[EntityVersion],
        removals: &[EntityKey],
        refs: &[RefChange],
        record: &HashedTransition,
        head: &Head,
    ) -> Result<CasOutcome, BackendError> {
        self.commit_record(
            expected,
            versions,
            removals,
            refs,
            CommitRecord::Hashed(record),
            head,
        )
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used, clippy::expect_used)]
mod tests {
    use super::*;
    use crate::Store;
    use crate::documents::{CommitBundle, EvidencePolicy, SeedEntity};
    use behavior_core::semantic::module::Module;
    use serde_json::json;
    use std::collections::BTreeMap;
    const CRASH_STAGES: &[&str] = &[
        "before-staging",
        "after-temp-create",
        "after-partial-write",
        "after-complete-write",
        "after-file-sync",
        "before-rename",
        "after-rename",
        "before-directory-sync",
        "after-directory-sync",
    ];
    #[cfg(feature = "journal-sqlite")]
    const WAL_CRASH_STAGES: &[&str] = &["before-sqlite-commit", "after-sqlite-commit"];

    #[test]
    fn crash_matrix_exercises_every_declared_publication_boundary() {
        let source = include_str!("journal.rs")
            .split("\nmod tests {")
            .next()
            .unwrap();
        let declared: std::collections::BTreeSet<_> = source
            .lines()
            .filter_map(|line| line.trim().strip_prefix("boundary(\""))
            .map(|line| line.split('"').next().unwrap())
            .collect();
        assert_eq!(declared.len(), 9);
        let exercised: std::collections::BTreeSet<_> = CRASH_STAGES.iter().copied().collect();
        assert_eq!(
            exercised, declared,
            "every publication boundary needs a real process exit"
        );
    }

    #[test]
    #[cfg(feature = "journal-sqlite")]
    fn wal_crash_matrix_exercises_every_declared_publication_boundary() {
        let declared: std::collections::BTreeSet<_> = include_str!("journal/wal.rs")
            .lines()
            .filter_map(|line| line.trim().strip_prefix("boundary(\""))
            .map(|line| line.split('"').next().unwrap())
            .collect();
        assert_eq!(declared, WAL_CRASH_STAGES.iter().copied().collect());
    }

    const NOW: &str = "2026-10-05T12:00:00Z";
    struct Root(PathBuf);
    impl Root {
        fn new() -> Self {
            let path = std::env::temp_dir().join(format!(
                "core038-journal-crash-{}-{}",
                std::process::id(),
                NEXT.fetch_add(1, Ordering::Relaxed)
            ));
            std::fs::create_dir(&path).unwrap();
            std::fs::set_permissions(&path, std::fs::Permissions::from_mode(0o700)).unwrap();
            Self(path)
        }
        fn backend(&self) -> JournalBackend {
            JournalBackend::open(&self.0).unwrap()
        }
    }
    impl Drop for Root {
        fn drop(&mut self) {
            std::fs::remove_dir_all(&self.0).unwrap();
        }
    }
    fn module() -> Module {
        behavior_core::admit(crate::conformance::LEDGER_WIRE).unwrap()
    }
    fn create(root: &Path, m: &Module) -> Store<JournalBackend> {
        create_with_backend(JournalBackend::open(root).unwrap(), m)
    }
    fn create_with_backend(backend: JournalBackend, m: &Module) -> Store<JournalBackend> {
        let seed = ["a1", "a2"]
            .into_iter()
            .map(|id| SeedEntity {
                entity: "Account".into(),
                value: json!({"id":id,"active":true,"balance":"10.00"}),
            })
            .collect();
        Store::create(
            backend,
            m,
            crate::store::genesis_for(m, EvidencePolicy::none(), seed),
        )
        .unwrap()
    }
    fn candidate(store: &Store<JournalBackend>, m: &Module) -> CommitBundle {
        store
            .evaluate(
                m,
                "transfer",
                &BTreeMap::from([("from_".into(), "a1".into()), ("to".into(), "a2".into())]),
                &json!({"amount":"1.00"}),
                &json!({}),
                NOW,
                None,
            )
            .unwrap()
            .bundle
            .unwrap()
    }
    #[test]
    fn one_journal_publication_checks_its_complete_product_once() {
        let m = module();
        for trusted in [false, true] {
            let root = Root::new();
            let seed = ["a1", "a2"]
                .into_iter()
                .map(|id| SeedEntity {
                    entity: "Account".into(),
                    value: json!({"id":id,"active":true,"balance":"10.00"}),
                })
                .collect();
            let genesis = if trusted {
                let policy = behavior_verify::governance::trusted::EvidencePolicyV2::from_json(
                    include_str!("../../../tests/fixtures/governance-v2/evidence-policy-none.json"),
                )
                .unwrap();
                crate::store::genesis_v2_for(&m, policy, seed).unwrap()
            } else {
                crate::store::genesis_for(&m, EvidencePolicy::none(), seed)
            };
            let mut reference =
                Store::create(crate::InMemoryBackend::new(), &m, genesis.clone()).unwrap();
            let original = reference
                .evaluate(
                    &m,
                    "transfer",
                    &BTreeMap::from([("from_".into(), "a1".into()), ("to".into(), "a2".into())]),
                    &json!({"amount":"1.00"}),
                    &json!({}),
                    NOW,
                    None,
                )
                .unwrap()
                .bundle
                .unwrap();
            let expected = reference
                .commit(&m, &original.evaluated_state, &original)
                .unwrap();
            let expected_record = reference.backend().record(1).unwrap().unwrap();
            let expected_head = reference.backend().head().unwrap().unwrap();
            let bundle = expected_record.bundle.as_ref().unwrap();
            #[cfg(feature = "validation-work")]
            behavior_core::eval::work::reset();
            let bundle_hash = bundle.hash().unwrap();
            let reference_hash = expected_record.hash().unwrap();
            #[cfg(feature = "validation-work")]
            let reference_hashes = behavior_core::eval::work::read().document_hash_calls;
            assert_eq!(expected_record.bundle_hash, bundle_hash);
            assert_eq!(expected.record_id, reference_hash);

            let mut action = expected_record.clone();
            action.bundle = None;
            action.bundle_hash.clear();
            #[cfg(feature = "validation-work")]
            behavior_core::eval::work::reset();
            let (new_record, new_hash, journal_text) =
                action.clone().hash_new_action(bundle.clone()).unwrap();
            #[cfg(feature = "validation-work")]
            {
                let actual_hashes = behavior_core::eval::work::read().document_hash_calls;
                assert_eq!(
                    reference_hashes - actual_hashes,
                    if trusted { 2 } else { 0 },
                    "only the repeated v2 bundle hash and its uncached candidate hash may disappear"
                );
            }
            assert_eq!(new_hash, reference_hash);
            assert_eq!(
                behavior_core::canonical::canonical(&new_record).unwrap(),
                behavior_core::canonical::canonical(&expected_record).unwrap()
            );

            let mut invalid_bundle = bundle.clone();
            invalid_bundle.record["state"]["floating"] = json!(1.25);
            assert_eq!(
                action
                    .clone()
                    .hash_new_action(invalid_bundle.clone())
                    .unwrap_err(),
                invalid_bundle.hash().unwrap_err()
            );
            if trusted {
                action.result_state.position += 1;
                let mut invalid_event = expected_record.clone();
                invalid_event.result_state.position += 1;
                assert_eq!(
                    action.hash_new_action(bundle.clone()).unwrap_err(),
                    invalid_event.hash().unwrap_err()
                );
            }
            let mut store = Store::create(root.backend(), &m, genesis).unwrap();
            let original = candidate(&store, &m);
            crate::memory::product_work::reset();
            let actual = store
                .commit(&m, &original.evaluated_state, &original)
                .unwrap();
            let checks = crate::memory::product_work::read();
            assert_eq!(actual, expected);
            assert_eq!(store.backend().record(1).unwrap().unwrap(), expected_record);
            assert_eq!(store.backend().head().unwrap().unwrap(), expected_head);
            assert!(store.backend().record(2).unwrap().is_none());
            let expected_entry = json!({
                "format": "behavior.journal.transition.v1",
                "record": expected_record,
                "head": expected_head,
            });
            let expected_bytes =
                behavior_core::canonical::to_canonical_string(&expected_entry).unwrap();
            assert_eq!(
                transition_text(journal_text.as_deref().unwrap(), &expected_head).unwrap(),
                Some(expected_bytes.clone())
            );
            assert_eq!(
                std::fs::read(root.0.join(name(1))).unwrap(),
                expected_bytes.as_bytes()
            );
            let reopened = root.backend();
            assert_eq!(reopened.record(1).unwrap().unwrap(), expected_record);
            assert_eq!(reopened.head().unwrap().unwrap(), expected_head);
            println!("trusted={trusted}, complete_product_checks={checks}");
            assert_eq!(
                checks, 1,
                "one locked publication must reuse its already checked immutable product"
            );
        }
    }

    #[test]
    fn checked_publication_orders_guard_callback_and_complete_cache_application() {
        use std::cell::Cell;
        let m = module();
        let seed = ["a1", "a2"]
            .into_iter()
            .map(|id| SeedEntity {
                entity: "Account".into(),
                value: json!({"id":id,"active":true,"balance":"10.00"}),
            })
            .collect();
        let genesis = crate::store::genesis_for(&m, EvidencePolicy::none(), seed);
        let mut reference = Store::create(crate::InMemoryBackend::new(), &m, genesis).unwrap();
        let before = reference.backend().clone();
        let bundle = reference
            .evaluate(
                &m,
                "transfer",
                &BTreeMap::from([("from_".into(), "a1".into()), ("to".into(), "a2".into())]),
                &json!({"amount":"1.00"}),
                &json!({}),
                NOW,
                None,
            )
            .unwrap()
            .bundle
            .unwrap();
        reference
            .commit(&m, &bundle.evaluated_state, &bundle)
            .unwrap();
        let record = reference.backend().record(1).unwrap().unwrap();
        let head = reference.backend().head().unwrap().unwrap();
        let versions = versions(&record);
        let removals = removals(&record);
        let parent = before.head().unwrap().unwrap().last_record;
        let before_debug = format!("{before:?}");
        let hashed = reference.hash_transition(record.clone()).unwrap();
        for input in [
            CommitRecord::Borrowed(&record),
            CommitRecord::Hashed(&hashed),
        ] {
            for mode in ["moved", "invalid", "error", "success"] {
                let mut cache = before.clone();
                let mut supplied_head = head.clone();
                if mode == "invalid" {
                    supplied_head.last_record.push('x');
                }
                let expected = if mode == "moved" {
                    "not-current"
                } else {
                    parent.as_str()
                };
                let publications = Cell::new(0);
                let result = cache.commit_with_publication(
                    expected,
                    &versions,
                    &removals,
                    &record.ref_changes,
                    input,
                    &supplied_head,
                    || {
                        publications.set(publications.get() + 1);
                        if mode == "error" {
                            Err(BackendError("injected publication failure".into()))
                        } else {
                            Ok(())
                        }
                    },
                );
                match mode {
                    "moved" => {
                        assert_eq!(result.unwrap(), CasOutcome::HeadMoved);
                        assert_eq!(publications.get(), 0);
                    }
                    "invalid" => {
                        assert!(result.is_err());
                        assert_eq!(publications.get(), 0);
                    }
                    "error" => {
                        assert_eq!(result.unwrap_err().0, "injected publication failure");
                        assert_eq!(publications.get(), 1);
                    }
                    "success" => {
                        assert_eq!(result.unwrap(), CasOutcome::Applied);
                        assert_eq!(publications.get(), 1);
                        let shared = cache.record_shared(1).unwrap().unwrap();
                        assert_eq!(shared.as_ref(), &record);
                        let same_owner = std::sync::Arc::ptr_eq(&shared, &hashed.shared_record());
                        assert_eq!(same_owner, matches!(input, CommitRecord::Hashed(_)));
                    }
                    _ => unreachable!(),
                }
                // Derived Debug includes every private cache/index field. Error
                // paths must preserve the whole original representation.
                let expected = if mode == "success" {
                    format!("{:?}", reference.backend())
                } else {
                    before_debug.clone()
                };
                assert_eq!(format!("{cache:?}"), expected, "{mode}");
            }
        }
    }

    // This runs normally as a no-op in the suite. Only its exact subprocess
    // invocation receives the fault environment; no process-global mutation.
    #[test]
    fn crash_worker() {
        let Some(root) = std::env::var_os("BEHAVIOR_JOURNAL_TEST_ROOT") else {
            return;
        };
        let m = module();
        let mode = std::env::var("BEHAVIOR_JOURNAL_TEST_MODE").unwrap();
        if mode == "creation" {
            create(Path::new(&root), &m);
        } else if mode == "migration-session" {
            use crate::store::session::{Establishment, Session};
            let (target, migration) = migration_fixture(&m);
            let mut store = Store::open(JournalBackend::open(Path::new(&root)).unwrap()).unwrap();
            let origin = store.history_at(0).unwrap();
            let modules = BTreeMap::new();
            let migrations = BTreeMap::new();
            let session = Session::open(
                &mut store,
                &m,
                Establishment {
                    expected_origin: &origin,
                    expected_head: &origin,
                    origin_program: &m,
                    historical_modules: &modules,
                    migrations: &migrations,
                    legacy_migration_evidence: None,
                },
            )
            .unwrap();
            session
                .prepare_migration(&target, &migration, NOW)
                .unwrap()
                .commit_with_recovery("original-migration")
                .unwrap();
        } else if mode == "session" {
            use crate::store::session::{Establishment, Session};
            #[cfg(feature = "journal-sqlite")]
            let backend = if std::env::var("BEHAVIOR_JOURNAL_TEST_FORMAT").as_deref() == Ok("wal") {
                JournalBackend::open_wal(Path::new(&root))
            } else {
                JournalBackend::open(Path::new(&root))
            };
            #[cfg(not(feature = "journal-sqlite"))]
            let backend = JournalBackend::open(Path::new(&root));
            let mut store = Store::open(backend.unwrap()).unwrap();
            let origin = store.history_at(0).unwrap();
            let head = store.current_history().unwrap();
            let modules = BTreeMap::new();
            let migrations = BTreeMap::new();
            let mut session = Session::open(
                &mut store,
                &m,
                Establishment {
                    expected_origin: &origin,
                    expected_head: &head,
                    origin_program: &m,
                    historical_modules: &modules,
                    migrations: &migrations,
                    legacy_migration_evidence: None,
                },
            )
            .unwrap();
            session.prepare(&request(), NOW, None).unwrap();
            let result = session.commit_with_recovery("original-request");
            if std::env::var("BEHAVIOR_JOURNAL_TEST_ACTION").unwrap() == "error" {
                assert!(result.is_err());
                std::process::exit(87);
            }
            result.unwrap();
        } else {
            let mut store = Store::open(JournalBackend::open(Path::new(&root)).unwrap()).unwrap();
            let b = candidate(&store, &m);
            let result = store.commit(&m, &b.evaluated_state, &b);
            if std::env::var("BEHAVIOR_JOURNAL_TEST_ACTION").unwrap() == "error" {
                assert!(result.is_err());
                std::process::exit(87);
            }
            result.unwrap();
        }
    }

    fn migration_fixture(source: &Module) -> (Module, behavior_core::migration::Migration) {
        let mut wire: serde_json::Value =
            serde_json::from_str(&behavior_core::serialize::to_wire_json(source)).unwrap();
        wire["entities"].as_array_mut().unwrap().push(json!({
            "name":"EmptyMigrationTarget", "fields":[],
            "loc":{"file":"journal-migration.beh","line":1}
        }));
        let target = behavior_core::admit(&wire.to_string()).unwrap();
        let migration = behavior_core::migration::admit_migration(
            source,
            &target,
            &json!({
                "migration_ir":"0.1", "name":"journal_response",
                "source":behavior_core::schema(source).hash,
                "target":behavior_core::schema(&target).hash,
                "constants":[], "requirements":[], "transforms":[], "retire":[]
            })
            .to_string(),
        )
        .unwrap();
        (target, migration)
    }

    #[test]
    fn migration_response_survives_real_process_exits() {
        use crate::recovery::MigrationRecoveryBackend;
        use crate::store::session::{Establishment, MigrationSession, Session, SessionStatus};
        let exe = std::env::current_exe().unwrap();
        let source = module();
        let (target, migration) = migration_fixture(&source);
        for trusted in [false, true] {
            for publication in ["operation", "transition"] {
                for &stage in CRASH_STAGES {
                    let root = Root::new();
                    let mut store = if trusted {
                        let policy = behavior_verify::governance::trusted::EvidencePolicyV2::from_json(
                            include_str!("../../../tests/fixtures/governance-v2/evidence-policy-none.json")
                        ).unwrap();
                        let seed = ["a1", "a2"]
                            .into_iter()
                            .map(|id| SeedEntity {
                                entity: "Account".into(),
                                value: json!({"id":id,"active":true,"balance":"10.00"}),
                            })
                            .collect();
                        Store::create(
                            root.backend(),
                            &source,
                            crate::store::genesis_v2_for(&source, policy, seed).unwrap(),
                        )
                        .unwrap()
                    } else {
                        create(&root.0, &source)
                    };
                    let origin = store.current_history().unwrap();
                    let modules = BTreeMap::from([
                        (source.behavior_version(), source.clone()),
                        (target.behavior_version(), target.clone()),
                    ]);
                    let migrations = crate::replay::Migrations::from([(
                        migration.hash(),
                        (migration.clone(), source.clone(), target.clone()),
                    )]);
                    let session = Session::open(
                        &mut store,
                        &source,
                        Establishment {
                            expected_origin: &origin,
                            expected_head: &origin,
                            origin_program: &source,
                            historical_modules: &modules,
                            migrations: &migrations,
                            legacy_migration_evidence: None,
                        },
                    )
                    .unwrap();
                    let operation = session.prepare_migration(&target, &migration, NOW).unwrap();
                    let original = operation.observation_text().to_owned();
                    drop(operation);
                    drop(store);
                    let child = std::process::Command::new(&exe)
                        .args(["--exact", "journal::tests::crash_worker", "--nocapture"])
                        .env("BEHAVIOR_JOURNAL_TEST_ROOT", &root.0)
                        .env("BEHAVIOR_JOURNAL_TEST_MODE", "migration-session")
                        .env("BEHAVIOR_JOURNAL_TEST_STAGE", stage)
                        .env("BEHAVIOR_JOURNAL_TEST_PUBLICATION", publication)
                        .env("BEHAVIOR_JOURNAL_TEST_ACTION", "exit")
                        .output()
                        .unwrap();
                    assert_eq!(
                        child.status.code(),
                        Some(86),
                        "{trusted}/{publication}/{stage}: {} {}",
                        String::from_utf8_lossy(&child.stdout),
                        String::from_utf8_lossy(&child.stderr)
                    );
                    let visible = [
                        "after-rename",
                        "before-directory-sync",
                        "after-directory-sync",
                    ]
                    .contains(&stage);
                    let published = publication == "transition" && visible;
                    let backend = root.backend();
                    let support = backend
                        .load_migration_operation("original-migration")
                        .unwrap()
                        .is_some();
                    assert_eq!(support, publication == "transition" || visible);
                    let mut store = Store::open(backend).unwrap();
                    let head = store.current_history().unwrap();
                    assert_eq!(head.position, u64::from(published));
                    let program = if published { &target } else { &source };
                    let expected = Establishment {
                        expected_origin: &origin,
                        expected_head: &head,
                        origin_program: &source,
                        historical_modules: &modules,
                        migrations: &migrations,
                        legacy_migration_evidence: None,
                    };
                    let mut operation = if support {
                        MigrationSession::recover(
                            &mut store,
                            program,
                            expected,
                            "original-migration",
                        )
                        .unwrap()
                    } else {
                        let session = Session::open(&mut store, &source, expected).unwrap();
                        let mut operation =
                            session.prepare_migration(&target, &migration, NOW).unwrap();
                        operation
                            .commit_with_recovery("original-migration")
                            .unwrap();
                        operation
                    };
                    if operation.status() == SessionStatus::Quarantined {
                        assert!(!operation.retry_pending().unwrap().publication.already);
                    }
                    assert_eq!(
                        operation.confirmed().unwrap().publication.already,
                        published
                    );
                    let mut bytes = Vec::new();
                    operation.deliver(&mut bytes).unwrap();
                    assert_eq!(bytes, original.as_bytes());
                    drop(operation);
                    assert_eq!(store.current().unwrap().position, 1);
                    assert!(store.backend().record(2).unwrap().is_none());
                }
            }
        }
    }

    fn request() -> behavior_core::invocation::RequestedInvocation {
        let (request, errors) = behavior_core::invocation::RequestedInvocation::decode(&json!({
            "format":"behavior.invocation.v1","capability":"transfer",
            "bindings":{"from_":{"entity":"Account","id":"a1"},"to":{"entity":"Account","id":"a2"}},
            "input":{"amount":"1.00"},"context":{}
        }).to_string()).unwrap();
        assert!(errors.is_empty());
        request.unwrap()
    }
    #[test]
    fn operation_response_survives_real_process_exits() {
        exercise_operation_response(
            JournalBackend::open,
            "files",
            CRASH_STAGES,
            &[
                "after-rename",
                "before-directory-sync",
                "after-directory-sync",
            ],
        );
    }
    #[test]
    #[cfg(feature = "journal-sqlite")]
    fn wal_operation_response_survives_real_process_exits() {
        exercise_operation_response(
            JournalBackend::open_wal,
            "wal",
            WAL_CRASH_STAGES,
            &["after-sqlite-commit"],
        );
    }
    #[test]
    #[cfg(feature = "journal-sqlite")]
    fn file_and_wal_roots_cannot_mix_publications() {
        let file_root = Root::new();
        let m = module();
        let _file = create(&file_root.0, &m);
        assert!(JournalBackend::open_wal(&file_root.0).is_err());
        assert!(!file_root.0.join(WAL_DATABASE).exists());

        let wal_root = Root::new();
        let stale_file = wal_root.backend();
        let _wal = create_with_backend(JournalBackend::open_wal(&wal_root.0).unwrap(), &m);
        assert!(JournalBackend::open(&wal_root.0).is_err());
        assert!(stale_file.head().is_err());
        assert!(!wal_root.0.join(name(0)).exists());
    }
    #[test]
    fn existing_file_handle_rejects_sqlite_marker() {
        let root = Root::new();
        let files = root.backend();
        File::create(root.0.join(WAL_DATABASE)).unwrap();
        assert!(files.head().is_err());
        assert!(!root.0.join(name(0)).exists());
    }
    fn exercise_operation_response(
        open: fn(&Path) -> Result<JournalBackend, BackendError>,
        format: &str,
        stages: &[&str],
        visible_stages: &[&str],
    ) {
        use crate::recovery::RecoveryBackend;
        use crate::store::session::{Establishment, Session, SessionStatus};
        let exe = std::env::current_exe().unwrap();
        let m = module();
        let reference_root = Root::new();
        let mut reference = create(&reference_root.0, &m);
        let origin = reference.current_history().unwrap();
        let original = reference
            .invoke(&m, &request(), NOW, None, None)
            .unwrap()
            .record
            .to_json_string();
        let modules = BTreeMap::from([(m.behavior_version(), m.clone())]);
        let migrations = BTreeMap::new();
        {
            let mut session = Session::open(
                &mut reference,
                &m,
                Establishment {
                    expected_origin: &origin,
                    expected_head: &origin,
                    origin_program: &m,
                    historical_modules: &modules,
                    migrations: &migrations,
                    legacy_migration_evidence: None,
                },
            )
            .unwrap();
            session.prepare(&request(), NOW, None).unwrap();
            session.commit_with_recovery("original-request").unwrap();
        }
        let committed = reference.current_history().unwrap();
        for publication in ["operation", "transition"] {
            for &stage in stages {
                let root = Root::new();
                let store = create_with_backend(open(&root.0).unwrap(), &m);
                assert_eq!(store.current_history().unwrap(), origin);
                drop(store);
                let child = std::process::Command::new(&exe)
                    .args(["--exact", "journal::tests::crash_worker", "--nocapture"])
                    .env("BEHAVIOR_JOURNAL_TEST_ROOT", &root.0)
                    .env("BEHAVIOR_JOURNAL_TEST_MODE", "session")
                    .env("BEHAVIOR_JOURNAL_TEST_FORMAT", format)
                    .env("BEHAVIOR_JOURNAL_TEST_STAGE", stage)
                    .env("BEHAVIOR_JOURNAL_TEST_PUBLICATION", publication)
                    .env("BEHAVIOR_JOURNAL_TEST_ACTION", "exit")
                    .output()
                    .unwrap();
                assert_eq!(
                    child.status.code(),
                    Some(86),
                    "{publication}/{stage}: {} {}",
                    String::from_utf8_lossy(&child.stdout),
                    String::from_utf8_lossy(&child.stderr)
                );
                let visible = visible_stages.contains(&stage);
                let published = publication == "transition" && visible;
                let backend = open(&root.0).unwrap();
                let support = backend
                    .load_operation("original-request")
                    .unwrap()
                    .is_some();
                assert_eq!(
                    support,
                    publication == "transition" || visible,
                    "{publication}/{stage}"
                );
                let mut store = Store::open(backend).unwrap();
                let expected_head = if published { &committed } else { &origin };
                assert_eq!(
                    &store.current_history().unwrap(),
                    expected_head,
                    "{publication}/{stage}"
                );
                let expected = Establishment {
                    expected_origin: &origin,
                    expected_head,
                    origin_program: &m,
                    historical_modules: &modules,
                    migrations: &migrations,
                    legacy_migration_evidence: None,
                };
                let mut session = if support {
                    Session::recover(&mut store, &m, expected, "original-request").unwrap()
                } else {
                    let mut session = Session::open(&mut store, &m, expected).unwrap();
                    session.prepare(&request(), NOW, None).unwrap();
                    session.commit_with_recovery("original-request").unwrap();
                    session
                };
                if session.status() == SessionStatus::Quarantined {
                    assert!(!session.retry_pending().unwrap().publication.already);
                }
                assert_eq!(session.confirmed().unwrap().publication.already, published);
                let mut bytes = Vec::new();
                session.deliver(&mut bytes).unwrap();
                assert_eq!(bytes, original.as_bytes());
                drop(session);
                assert_eq!(store.current_history().unwrap(), committed);
                assert!(store.backend().record(2).unwrap().is_none());
            }
        }
    }
    #[test]
    fn publication_crash_boundaries() {
        let exe = std::env::current_exe().unwrap();
        let m = module();
        for mode in ["creation", "transition"] {
            for &stage in CRASH_STAGES {
                let root = Root::new();
                let original = if mode == "transition" {
                    let store = create(&root.0, &m);
                    Some(candidate(&store, &m))
                } else {
                    None
                };
                let child = std::process::Command::new(&exe)
                    .args(["--exact", "journal::tests::crash_worker", "--nocapture"])
                    .env("BEHAVIOR_JOURNAL_TEST_ROOT", &root.0)
                    .env("BEHAVIOR_JOURNAL_TEST_MODE", mode)
                    .env("BEHAVIOR_JOURNAL_TEST_STAGE", stage)
                    .env("BEHAVIOR_JOURNAL_TEST_ACTION", "exit")
                    .output()
                    .unwrap();
                assert_eq!(
                    child.status.code(),
                    Some(86),
                    "{mode}/{stage}: {} {}",
                    String::from_utf8_lossy(&child.stdout),
                    String::from_utf8_lossy(&child.stderr)
                );
                let published = [
                    "after-rename",
                    "before-directory-sync",
                    "after-directory-sync",
                ]
                .contains(&stage);
                let backend = root.backend();
                if mode == "creation" {
                    assert_eq!(backend.genesis().unwrap().is_some(), published, "{stage}");
                    assert_eq!(create(&root.0, &m).current().unwrap().position, 0);
                } else {
                    let mut store = Store::open(backend).unwrap();
                    assert_eq!(
                        store.current().unwrap().position,
                        u64::from(published),
                        "{stage}"
                    );
                    let b = original.unwrap();
                    assert_eq!(
                        store.commit(&m, &b.evaluated_state, &b).unwrap().already,
                        published
                    );
                    assert_eq!(store.current().unwrap().position, 1);
                    assert!(store.backend().record(2).unwrap().is_none());
                }
            }
        }
    }

    #[test]
    fn operational_errors_preserve_uncertain_acceptance_and_exact_retry() {
        let exe = std::env::current_exe().unwrap();
        let m = module();
        for stage in [
            "before-staging",
            "before-rename",
            "before-directory-sync",
            "after-directory-sync",
        ] {
            let root = Root::new();
            let store = create(&root.0, &m);
            let original = candidate(&store, &m);
            drop(store);
            let child = std::process::Command::new(&exe)
                .args(["--exact", "journal::tests::crash_worker", "--nocapture"])
                .env("BEHAVIOR_JOURNAL_TEST_ROOT", &root.0)
                .env("BEHAVIOR_JOURNAL_TEST_MODE", "transition")
                .env("BEHAVIOR_JOURNAL_TEST_STAGE", stage)
                .env("BEHAVIOR_JOURNAL_TEST_ACTION", "error")
                .output()
                .unwrap();
            assert_eq!(
                child.status.code(),
                Some(87),
                "{stage}: {} {}",
                String::from_utf8_lossy(&child.stdout),
                String::from_utf8_lossy(&child.stderr)
            );
            let published = ["before-directory-sync", "after-directory-sync"].contains(&stage);
            let mut reopened = Store::open(root.backend()).unwrap();
            assert_eq!(reopened.current().unwrap().position, u64::from(published));
            assert_eq!(
                reopened
                    .commit(&m, &original.evaluated_state, &original)
                    .unwrap()
                    .already,
                published
            );
            assert_eq!(reopened.current().unwrap().position, 1);
            assert!(reopened.backend().record(2).unwrap().is_none());
        }
    }
}
