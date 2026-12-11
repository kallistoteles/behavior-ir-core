//! SQLite transport for the existing immutable Journal documents.
//! The caller holds Journal's stable writer lock for every database operation.
use super::{BackendError, MAX_ENTRY_BYTES, O_NOFOLLOW, WAL_DATABASE, boundary, error};
use rusqlite::config::DbConfig;
use rusqlite::{Connection, OpenFlags, OptionalExtension, TransactionBehavior, params};
use std::fs::{File, OpenOptions};
use std::path::Path;
use std::{io::ErrorKind, os::unix::fs::OpenOptionsExt, time::Duration};

const WAL: &str = "journal.sqlite3-wal";
const O_NONBLOCK: i32 = 0o4000;
const APPLICATION_ID: u32 = 0x4249_5231;
const VERSION: u32 = 1;
const SCHEMA: &str = "CREATE TABLE publication (name TEXT NOT NULL PRIMARY KEY, \
    payload BLOB NOT NULL CHECK(length(payload) <= 33554432)) STRICT, WITHOUT ROWID";

pub(super) struct Wal {
    connection: Connection,
}

fn regular_file(path: &Path) -> Result<Option<File>, BackendError> {
    match OpenOptions::new()
        .read(true)
        .custom_flags(O_NOFOLLOW | O_NONBLOCK)
        .open(path)
    {
        Ok(file) if file.metadata().map_err(error)?.is_file() => Ok(Some(file)),
        Ok(_) => Err(error("journal database entry is not a regular file")),
        Err(e) if e.kind() == ErrorKind::NotFound => Ok(None),
        Err(e) => Err(error(e)),
    }
}

fn inventory(root: &Path) -> Result<bool, BackendError> {
    let mut database = false;
    let mut sidecars = false;
    for entry in std::fs::read_dir(root).map_err(error)? {
        let entry = entry.map_err(error)?;
        let name = entry.file_name();
        match name.to_str() {
            Some("writer.lock") => continue,
            Some(WAL_DATABASE) => database = true,
            Some(WAL | "journal.sqlite3-shm" | "journal.sqlite3-journal") => sidecars = true,
            _ => return Err(error("unexpected entry in SQLite journal directory")),
        }
        let _ = regular_file(&entry.path())?
            .ok_or_else(|| error("SQLite journal directory changed while opening"))?;
    }
    if sidecars && !database {
        return Err(error("SQLite journal sidecars have no database"));
    }
    Ok(database)
}

impl Wal {
    pub(super) fn open(root: &Path, directory: &File) -> Result<Self, BackendError> {
        let path = root.join(WAL_DATABASE);
        if !inventory(root)? {
            OpenOptions::new()
                .write(true)
                .create_new(true)
                .mode(0o600)
                .custom_flags(O_NOFOLLOW)
                .open(&path)
                .map_err(error)?;
        }
        let mut connection = Connection::open_with_flags(
            path,
            OpenFlags::SQLITE_OPEN_READ_WRITE | OpenFlags::SQLITE_OPEN_NOFOLLOW,
        )
        .map_err(error)?;
        connection
            .busy_timeout(Duration::from_secs(5))
            .map_err(error)?;
        if !connection
            .set_db_config(DbConfig::SQLITE_DBCONFIG_NO_CKPT_ON_CLOSE, true)
            .map_err(error)?
        {
            return Err(error("cannot keep SQLite WAL across handle closure"));
        }
        connection
            .pragma_update(None, "synchronous", "FULL")
            .map_err(error)?;
        connection
            .pragma_update(None, "wal_autocheckpoint", 1000)
            .map_err(error)?;
        let id: u32 = connection
            .pragma_query_value(None, "application_id", |r| r.get(0))
            .map_err(error)?;
        let version: u32 = connection
            .pragma_query_value(None, "user_version", |r| r.get(0))
            .map_err(error)?;
        if id == 0 && version == 0 {
            let count: i64 = connection
                .query_row("SELECT count(*) FROM sqlite_schema", [], |row| row.get(0))
                .map_err(error)?;
            if count != 0 {
                return Err(error("unrecognized SQLite journal schema"));
            }
            let mode: String = connection
                .query_row("PRAGMA journal_mode=WAL", [], |row| row.get(0))
                .map_err(error)?;
            if mode != "wal" {
                return Err(error("SQLite journal could not enable WAL"));
            }
            let create = connection
                .transaction_with_behavior(TransactionBehavior::Immediate)
                .map_err(error)?;
            create.execute_batch(SCHEMA).map_err(error)?;
            create
                .pragma_update(None, "application_id", APPLICATION_ID)
                .map_err(error)?;
            create
                .pragma_update(None, "user_version", VERSION)
                .map_err(error)?;
            create.commit().map_err(error)?;
        } else if (id, version) != (APPLICATION_ID, VERSION) {
            return Err(error("unsupported SQLite journal format"));
        }
        let schema: String = connection
            .query_row(
                "SELECT sql FROM sqlite_schema WHERE name = 'publication' AND type = 'table'",
                [],
                |r| r.get(0),
            )
            .map_err(error)?;
        let schema_count: i64 = connection
            .query_row("SELECT count(*) FROM sqlite_schema", [], |r| r.get(0))
            .map_err(error)?;
        let mode: String = connection
            .pragma_query_value(None, "journal_mode", |r| r.get(0))
            .map_err(error)?;
        let synchronous: u32 = connection
            .pragma_query_value(None, "synchronous", |r| r.get(0))
            .map_err(error)?;
        if schema != SCHEMA || schema_count != 1 || mode != "wal" || synchronous != 2 {
            return Err(error(
                "unexpected SQLite journal schema or durability settings",
            ));
        }
        if regular_file(&root.join(WAL))?.is_none() {
            // Create a persistent WAL before a publication can be acknowledged.
            connection
                .execute_batch("BEGIN IMMEDIATE; PRAGMA user_version=1; COMMIT")
                .map_err(error)?;
        }
        if regular_file(&root.join(WAL))?.is_none() {
            return Err(error("SQLite journal WAL is missing"));
        }
        directory.sync_all().map_err(error)?;
        Ok(Self { connection })
    }

    pub(super) fn visit_names(
        &self,
        mut visit: impl FnMut(&str) -> Result<(), BackendError>,
    ) -> Result<(), BackendError> {
        let mut query = self
            .connection
            .prepare("SELECT name FROM publication")
            .map_err(error)?;
        let mut rows = query.query([]).map_err(error)?;
        while let Some(row) = rows.next().map_err(error)? {
            visit(row.get_ref(0).map_err(error)?.as_str().map_err(error)?)?;
        }
        Ok(())
    }

    pub(super) fn read(&self, name: &str) -> Result<Option<Vec<u8>>, BackendError> {
        let mut query = self.connection.prepare_cached(
            "SELECT CASE WHEN length(payload) <= ?2 THEN payload END FROM publication WHERE name = ?1"
        ).map_err(error)?;
        let bytes: Option<Option<Vec<u8>>> = query
            .query_row(
                params![name, i64::try_from(MAX_ENTRY_BYTES).map_err(error)?],
                |r| r.get(0),
            )
            .optional()
            .map_err(error)?;
        bytes
            .map(|value| value.ok_or_else(|| error("journal entry exceeds 32MiB")))
            .transpose()
    }

    pub(super) fn contains(&self, name: &str) -> Result<bool, BackendError> {
        self.connection
            .prepare_cached("SELECT EXISTS(SELECT 1 FROM publication WHERE name = ?1)")
            .map_err(error)?
            .query_row([name], |row| row.get(0))
            .map_err(error)
    }

    pub(super) fn publish(&mut self, name: &str, bytes: &[u8]) -> Result<(), BackendError> {
        let txn = self
            .connection
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(error)?;
        txn.execute(
            "INSERT INTO publication (name, payload) VALUES (?1, ?2)",
            params![name, bytes],
        )
        .map_err(error)?;
        boundary("before-sqlite-commit", name)?;
        txn.commit().map_err(error)?;
        boundary("after-sqlite-commit", name)
    }

    pub(super) fn finish_visible_write(root: &Path, directory: &File) -> Result<(), BackendError> {
        // A writer may have exited after writing a visible commit frame and
        // before FULL synchronization returned. Repair before exposing the row.
        regular_file(&root.join(WAL_DATABASE))?
            .ok_or_else(|| error("SQLite journal database is missing"))?
            .sync_all()
            .map_err(error)?;
        if let Some(wal) = regular_file(&root.join(WAL))? {
            wal.sync_all().map_err(error)?;
        }
        directory.sync_all().map_err(error)
    }
}
