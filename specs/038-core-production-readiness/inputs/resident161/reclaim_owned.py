"""Reclaim only the closed probe directory after comparing its published archive."""

import base64
import json
import os
from pathlib import Path
import re
import stat
import sys
import urllib.request

from archive_owned import file_id
from storage_probe import HERE, FORBIDDEN, available, data, dump


def main(commit):
    assert re.fullmatch(r"[a-f0-9]{40}", commit)
    profile = json.loads(data(HERE / "profile.json"))
    result = json.loads(data(HERE / "result.json"))
    manifest = json.loads(data(HERE / "archive-manifest.json"))
    assert result["status"] == "passed_diagnostic" and manifest["verified_roundtrip"]
    assert manifest["owner"] == result["owned_directory"]
    assert available(profile["physical_mount"]) < profile["minimum_data_free_bytes"] + profile["maximum_owned_data_bytes"]
    owner = Path(manifest["owner"])
    assert owner.parent == Path(profile["scratch_parent"])
    assert owner.name.startswith("core038-resident161-storage-")
    owner_stat = owner.lstat()
    assert stat.S_ISDIR(owner_stat.st_mode)
    assert (owner_stat.st_dev, owner_stat.st_ino) == (manifest["owner_device"], manifest["owner_inode"])

    url = ("https://api.github.com/repos/kallistoteles/behavior-ir-core/contents/"
           "specs/038-core-production-readiness/evidence/resident161/closed-storage.tar.xz?ref=" + commit)
    request = urllib.request.Request(url, headers={"User-Agent":"core-qualification"})
    with urllib.request.urlopen(request, timeout=15) as result:
        body = result.read(1024**2 + 1)
    assert len(body) <= 1024**2
    version = json.loads(body)
    assert version["encoding"] == "base64"
    hosted = base64.b64decode("".join(version["content"].splitlines()), validate=True)
    archive = HERE / "closed-storage.tar.xz"
    assert file_id(archive) == manifest["archive"] and hosted == data(archive)

    directories = {".": stat.S_IMODE(owner_stat.st_mode)}
    files = {}
    for folder, dirs, names in os.walk(owner, followlinks=False):
        assert not FORBIDDEN.intersection(dirs) and not FORBIDDEN.intersection(names)
        for name in dirs + names:
            path = Path(folder) / name
            relative = path.relative_to(owner).as_posix()
            meta = path.lstat()
            mode = stat.S_IMODE(meta.st_mode)
            assert meta.st_dev == owner_stat.st_dev and not stat.S_ISLNK(meta.st_mode)
            if stat.S_ISDIR(meta.st_mode):
                by_mode = directories
                entry = mode
            else:
                assert stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1
                by_mode = files
                entry = {**file_id(path), "mode":mode}
            by_mode[relative] = entry
    assert directories == manifest["directories"] and files == manifest["files"]
    before = available(profile["physical_mount"])
    for name in files:
        (owner / name).unlink()
    for name in sorted(directories, key=lambda value: (value.count("/"), value != "."), reverse=True):
        (owner / name).rmdir()
    after = available(profile["physical_mount"])
    assert not owner.exists()
    dump(HERE / "reclamation.json", {
        "format":"core038.resident161-qualified-reclamation.v1", "owner":str(owner),
        "archived_commit":commit,"archive_git_blob":version["sha"],"archive":manifest["archive"],
        "removed_files":len(files), "before_data_free_bytes":before, "after_data_free_bytes":after,
        "observed_net_reclaimed_bytes":after-before,
    })
    print(after-before)


if __name__ == "__main__":
    main(sys.argv[1])
