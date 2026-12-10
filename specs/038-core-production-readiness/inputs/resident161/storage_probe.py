"""Reproduce the two ordered durable writes with archived Core products."""

from contextlib import contextmanager, closing
from dataclasses import dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import resource
import sqlite3
import subprocess
import sys
import tempfile
from time import monotonic_ns

HERE = Path(__file__).absolute().parent
ARCHIVE = Path("/dev/shm/core038-resident160/runs/candidate/n256-h8/journal")
REFERENCE = Path("/dev/shm/core038-endpoint154-inputs/runs/n256-h8.products.json")
MIB = 1024**2
FORBIDDEN = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json"}
SCHEMA = """
CREATE TABLE support (
    id TEXT PRIMARY KEY,
    parent_position INTEGER NOT NULL,
    parent_record TEXT NOT NULL,
    parent_state TEXT NOT NULL,
    payload BLOB NOT NULL
) STRICT;
CREATE TABLE event (
    position INTEGER PRIMARY KEY,
    identity TEXT NOT NULL,
    state TEXT NOT NULL,
    operation_id TEXT UNIQUE REFERENCES support(id),
    payload BLOB NOT NULL
) STRICT;
"""


def data(path):
    assert not FORBIDDEN.intersection(path.parts)
    assert path.is_file() and not path.is_symlink()
    with path.open("rb") as stream:
        raw = stream.read(4*MIB + 1)
    assert len(raw) <= 4*MIB
    return raw


def identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


@dataclass(frozen=True)
class Event:
    head: tuple[int, str, str]
    payload: bytes

    @property
    def filename(self):
        return f"journal-{self.head[0]:020}.json"


@dataclass(frozen=True)
class Operation:
    id: str
    expected: tuple[int, str, str]
    support: bytes
    event: Event

    @property
    def filename(self):
        return f"operation-{self.id}.json"


def inputs(profile, child=False):
    expected = json.loads(data(REFERENCE))
    origin = profile["initial_history"]
    through = origin + (1 if child else profile["warmup"] + profile["samples"])
    events, operations, pins = [], [], {}

    def bound(filename):
        raw = data(ARCHIVE / filename)
        assert identity(raw) == expected["journal/" + filename]
        pins[filename] = identity(raw)
        return raw

    for position in range(through + 1):
        raw = bound(f"journal-{position:020}.json")
        entry = json.loads(raw)
        head = entry["head"]
        assert head["state_ref"]["position"] == position
        current = Event((position, head["last_record"], head["state_ref"]["state"]), raw)
        if position:
            assert entry["record"]["previous_record"] == events[-1].head[1]
            assert entry["record"]["result_state"] == head["state_ref"]
        else:
            assert "genesis" in entry and "record" not in entry
        if position > origin:
            operation_id = f"operation-{position-origin-1:04}"
            support = bound(f"operation-{operation_id}.json")
            retained = json.loads(support)
            parent = retained["parent"]
            assert retained["operation_id"] == operation_id
            assert retained["bundle"] == entry["record"]["bundle"]
            assert parent["store"] == events[0].head[1]
            previous = (parent["position"], parent["record"], parent["state"])
            assert previous == events[-1].head
            assert retained["bundle"]["evaluated_history"] == parent
            operations.append(Operation(operation_id, previous, support, current))
        events.append(current)
    return events[:origin+1], operations, pins


def sync_dir(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class FilePublication:
    """The existing file publication syscall sequence, with prevalidated Core bytes."""

    def __init__(self, path, prefix):
        self.path = path
        self.current = prefix[-1].head
        self.lock = (path / "writer.lock").open("xb")
        self.directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
        for event in prefix:
            with (path / event.filename).open("xb") as stream:
                stream.write(event.payload)
                stream.flush()
                os.fsync(stream.fileno())
        os.fsync(self.directory)

    @contextmanager
    def locked(self):
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(self.lock, fcntl.LOCK_UN)

    def write(self, name, payload):
        temp = self.path / ("stage-" + name)
        with temp.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
            os.rename(temp, self.path / name)
            os.fsync(self.directory)

    def retain(self, pair):
        with self.locked():
            path = self.path / pair.filename
            if path.exists():
                if data(path) != pair.support:
                    raise ValueError("conflicting original operation")
                return
            self.write(pair.filename, pair.support)

    def publish(self, pair):
        with self.locked():
            if self.current != pair.expected:
                return False
            assert (self.path / pair.filename).is_file()
            self.write(pair.event.filename, pair.event.payload)
            self.current = pair.event.head
            return True

    def close(self):
        self.lock.close()
        os.close(self.directory)


def open_wal(path, profile, create=False):
    db = sqlite3.connect(path, isolation_level=None, timeout=profile["connection_timeout_seconds"])
    if create:
        assert db.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
    assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA foreign_keys=ON")
    threshold = int(profile["wal_autocheckpoint_pages"])
    assert db.execute(f"PRAGMA wal_autocheckpoint={threshold}").fetchone()[0] == threshold
    assert db.execute("PRAGMA synchronous").fetchone()[0] == 2
    assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    return db


@contextmanager
def transaction(db, phase="", stop=None):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        if stop == phase + "-before-commit":
            os._exit(73)
        db.execute("COMMIT")
        if stop == phase + "-after-commit":
            os._exit(73)
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


class WalPublication:
    """Keep immutable original support and publish one exact-parent event."""

    def __init__(self, path, profile, prefix=None):
        self.db = open_wal(path, profile, create=prefix is not None)
        if prefix is not None:
            self.db.executescript(SCHEMA)
            with transaction(self.db):
                self.db.executemany("INSERT INTO event VALUES (?, ?, ?, NULL, ?)",
                                    [(*event.head, event.payload) for event in prefix])
            sync_dir(path.parent)

    def saved(self, pair):
        return self.db.execute("SELECT parent_position,parent_record,parent_state,payload FROM support WHERE id=?",
                               (pair.id,)).fetchone()

    def retain(self, pair, stop=None):
        with transaction(self.db, "support", stop):
            old = self.saved(pair)
            if old is None:
                self.db.execute("INSERT INTO support VALUES (?, ?, ?, ?, ?)", (pair.id, *pair.expected, pair.support))
            elif old != (*pair.expected, pair.support):
                raise ValueError("conflicting original operation")

    def head(self):
        return self.db.execute("SELECT position,identity,state FROM event ORDER BY position DESC LIMIT 1").fetchone()

    def publish(self, pair, stop=None):
        with transaction(self.db, "event", stop):
            if self.head() != pair.expected:
                return False
            if self.saved(pair) != (*pair.expected, pair.support):
                raise ValueError("missing or different retained original")
            assert pair.event.head[0] == pair.expected[0] + 1
            self.db.execute("INSERT INTO event VALUES (?, ?, ?, ?, ?)", (*pair.event.head, pair.id, pair.event.payload))
            return True

    def close(self):
        self.db.close()


def available(path):
    value = os.statvfs(path)
    return value.f_bavail * value.f_frsize


def guard(path, profile):
    assert available("/") >= profile["minimum_root_free_bytes"], "root free-space floor"
    assert available(profile["physical_mount"]) >= profile["minimum_data_free_bytes"], "data free-space floor"
    used = 0
    for root, dirs, names in os.walk(path, followlinks=False):
        assert not FORBIDDEN.intersection(Path(root).parts)
        assert not FORBIDDEN.intersection(dirs)
        for name in names:
            assert name not in FORBIDDEN
            file = Path(root) / name
            assert not file.is_symlink()
            used += file.lstat().st_blocks * 512
    assert used <= profile["maximum_owned_data_bytes"], "owned storage cap"
    return used


def check_wal(db, prefix, operations):
    assert db.execute("PRAGMA quick_check").fetchall() == [("ok",)]
    stored = db.execute("SELECT position,identity,state,operation_id,payload FROM event ORDER BY position").fetchall()
    expected = [(*event.head, None, event.payload) for event in prefix]
    expected.extend((*pair.event.head, pair.id, pair.event.payload) for pair in operations)
    assert stored == expected
    assert db.execute("SELECT count(*) FROM support").fetchone()[0] == len(operations)
    for pair in operations:
        assert db.execute("SELECT parent_position,parent_record,parent_state,payload FROM support WHERE id=?",
                          (pair.id,)).fetchone() == (*pair.expected, pair.support)


def measure(arm, where, profile, prefix, operations, owner):
    where.mkdir()
    physical = where / "core.sqlite"
    start = monotonic_ns()
    store = FilePublication(where, prefix) if arm == "files" else WalPublication(physical, profile, prefix)
    established = monotonic_ns() - start
    points, peak = [], guard(owner, profile)
    try:
        for pair in operations:
            t = monotonic_ns()
            store.retain(pair)
            support = monotonic_ns()
            assert store.publish(pair)
            done = monotonic_ns()
            row = {"operation": pair.id, "position": pair.event.head[0], "support_ns": support-t,
                   "event_ns": done-support, "total_ns": done-t}
            if arm == "wal":
                row["wal_bytes_after"] = physical.with_name("core.sqlite-wal").stat().st_size
            points.append(row)
            peak = max(peak, guard(owner, profile))
        if arm == "wal":
            with closing(open_wal(physical, profile)) as reopened:
                check_wal(reopened, prefix, operations)
        else:
            for event in prefix:
                assert data(where / event.filename) == event.payload
            for pair in operations:
                assert data(where / pair.filename) == pair.support
                assert data(where / pair.event.filename) == pair.event.payload
    finally:
        t = monotonic_ns()
        store.close()
        close_ns = monotonic_ns() - t
    if arm == "wal":
        with closing(open_wal(physical, profile)) as reopened:
            check_wal(reopened, prefix, operations)
    return {"mode":arm, "establishment_ns":established, "close_ns":close_ns,
            "peak_observed_owned_bytes":peak, "samples":points, "exact_reopened":True}


def child(profile, paths, operations):
    path, mode = Path(paths[0]), paths[1]
    first = operations[0]
    with closing(WalPublication(path, profile)) as store:
        if mode.startswith("support"):
            store.retain(first, mode)
        elif mode.startswith("event"):
            store.retain(first)
            store.publish(first, mode)
        else:
            assert mode == "race"
            print("applied" if store.publish(first) else "conflict", flush=True)


def controls(owner, profile, prefix, operations):
    exits = []
    first = operations[0]
    for mode in ("support-before-commit", "support-after-commit", "event-before-commit", "event-after-commit"):
        path = owner / (mode + ".sqlite")
        with closing(WalPublication(path, profile, prefix)):
            pass
        out = subprocess.run([sys.executable, "-B", __file__, "child", str(path), mode],
                             timeout=10, capture_output=True)
        assert out.returncode == 73, out.stderr.decode()
        with closing(WalPublication(path, profile)) as reopened:
            present = reopened.saved(first)
            expected = None if mode == "support-before-commit" else (*first.expected, first.support)
            assert present == expected
            commited = mode == "event-after-commit"
            assert reopened.head() == (first.event.head if commited else prefix[-1].head)
            check_wal(reopened.db, prefix, [first] if commited else []) if commited else None
            exits.append({"exit":mode, "support_present":present is not None, "event_present":commited})
        guard(owner, profile)

    path = owner / "race.sqlite"
    with closing(WalPublication(path, profile, prefix)) as keeper:
        try:
            keeper.publish(first)
        except ValueError as error:
            assert str(error) == "missing or different retained original"
        else:
            raise AssertionError("event accepted without original support")
        keeper.retain(first)
        keeper.retain(first)
        other = Operation(first.id, first.expected, first.support + b" ", first.event)
        try:
            keeper.retain(other)
        except ValueError as error:
            assert str(error) == "conflicting original operation"
        else:
            raise AssertionError("conflicting original support replaced")
        workers = [subprocess.Popen([sys.executable, "-B", __file__, "child", str(path), "race"],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(2)]
        try:
            outcomes = []
            for worker in workers:
                stdout, stderr = worker.communicate(timeout=10)
                assert worker.returncode == 0, stderr.decode()
                outcomes.append(stdout.strip().decode())
            assert sorted(outcomes) == ["applied", "conflict"]
        finally:
            for worker in workers:
                if worker.poll() is None:
                    worker.kill()
                    worker.wait(timeout=5)
        check_wal(keeper.db, prefix, [first])
    guard(owner, profile)
    return {"process_exits":exits, "competing_writers":sorted(outcomes),
            "missing_support_rejected":True,"equal_retain_idempotent":True,"conflicting_id_rejected":True}


def main():
    raw_profile = data(HERE / "profile.json")
    profile = json.loads(raw_profile)
    assert sqlite3.sqlite_version == profile["sqlite_version"]
    for name, value in ((resource.RLIMIT_AS, profile["maximum_address_space_bytes"]),
                        (resource.RLIMIT_CPU, profile["maximum_process_cpu_seconds"]),
                        (resource.RLIMIT_FSIZE, profile["maximum_file_bytes"]), (resource.RLIMIT_CORE, 0)):
        resource.setrlimit(name, (value, value))
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    os.umask(0o077)
    prefix, operations, pins = inputs(profile, child=len(sys.argv) > 1)
    if len(sys.argv) > 1:
        assert sys.argv[1] == "child" and len(sys.argv) == 4
        return child(profile, sys.argv[2:], operations)
    output = HERE / "result.json"
    root = Path(profile["scratch_parent"])
    record = {"format":"core038.resident161-storage-seam-result.v1",
              "profile":identity(raw_profile), "fixtures":pins, "runs":[],
              "production_acceptance":False, "status":"preflight"}
    dump(output, record)
    try:
        before = available(profile["physical_mount"])
        assert before >= profile["minimum_data_free_bytes"] + profile["maximum_owned_data_bytes"]
        assert available("/") >= profile["minimum_root_free_bytes"]
        mount = subprocess.run(["findmnt", "-rn", "-o", "TARGET,FSTYPE,SOURCE", "--target", str(root)],
                               check=True, capture_output=True, text=True, timeout=5).stdout.split()
        assert mount[:2] == [profile["physical_mount"], profile["filesystem"]] and len(mount) == 3
        record["filesystem"] = {"mount":mount[0],"type":mount[1],"device":mount[2]}
        owned = Path(tempfile.mkdtemp(prefix="core038-resident161-storage-", dir=root))
        sync_dir(root)
        record["owned_directory"] = str(owned)
        with closing(sqlite3.connect(":memory:")) as db:
            record["sqlite"] = {"version":sqlite3.sqlite_version,
                                "source":db.execute("SELECT sqlite_source_id()").fetchone()[0],
                                "compile_options":[line[0] for line in db.execute("PRAGMA compile_options")]}
        record["status"] = "running"
        dump(output, record)
        for number, order in enumerate(profile["orders"]):
            for arm in order:
                record["runs"].append(measure(arm, owned / f"{number}-{arm}", profile, prefix, operations, owned))
                dump(output, record)
                print(number, arm, flush=True)
        record["controls"] = controls(owned, profile, prefix, operations)
        record["owned_bytes"] = guard(owned, profile)
        record["status"] = "passed_diagnostic"
    except BaseException as error:
        record["error"] = f"{type(error).__name__}: {error}"
        record["status"] = "incomplete"
        raise
    finally:
        dump(output, record)


if __name__ == "__main__":
    main()
