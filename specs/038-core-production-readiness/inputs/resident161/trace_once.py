"""Trace separately marked support and event writes after initialization."""

from contextlib import closing
import json
import os
from pathlib import Path
import resource

from storage_probe import HERE, FilePublication, WalPublication, data, guard, inputs, sync_dir


def main():
    profile = json.loads(data(HERE / "profile.json"))
    report = json.loads(data(HERE / "result.json"))
    assert report["status"] == "passed_diagnostic"
    owner = Path(report["owned_directory"])
    assert owner.parent == Path(profile["scratch_parent"])
    assert owner.name.startswith("core038-resident161-storage-")
    assert not owner.is_symlink()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    for kind, cap in ((resource.RLIMIT_AS, profile["maximum_address_space_bytes"]),
                      (resource.RLIMIT_CPU, 30), (resource.RLIMIT_FSIZE, profile["maximum_file_bytes"]),
                      (resource.RLIMIT_CORE, 0)):
        resource.setrlimit(kind, (cap, cap))
    guard(owner, profile)
    prefix, [sample], _ = inputs(profile, child=True)
    run = owner / "trace"
    run.mkdir(mode=0o700)
    for arm in ("files", "wal"):
        where = run / arm
        where.mkdir(mode=0o700)
        store = (FilePublication(where, prefix) if arm == "files" else
                 WalPublication(where / "core.sqlite", profile, prefix))
        with closing(store):
            names = tuple(f"mark-{arm}-{phase}" for phase in ("begin-support", "end-support", "begin-event", "end-event"))
            for name in names:
                (where / name).touch(exist_ok=False)
            sync_dir(where)

            def mark(label):
                os.close(os.open(where / label, os.O_RDONLY | os.O_NOFOLLOW))

            begin_support, end_support, begin_event, end_event = names
            mark(begin_support)
            store.retain(sample)
            mark(end_support)
            mark(begin_event)
            assert store.publish(sample)
            mark(end_event)
        guard(owner, profile)


if __name__ == "__main__":
    main()
