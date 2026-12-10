"""Verify a lossless archive of the closed Stage 161 storage probe."""

import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import tarfile

from storage_probe import HERE, FORBIDDEN, data, dump


def file_id(path):
    digest = hashlib.sha256()
    count = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024**2), b""):
            digest.update(block)
            count += len(block)
    return {"bytes": count, "sha256": digest.hexdigest()}


def main():
    for kind, cap in ((resource.RLIMIT_AS, 768*1024**2), (resource.RLIMIT_CPU, 90),
                      (resource.RLIMIT_FSIZE, 32*1024**2), (resource.RLIMIT_CORE, 0)):
        resource.setrlimit(kind, (cap, cap))
    result = json.loads(data(HERE / "result.json"))
    profile = json.loads(data(HERE / "profile.json"))
    independent = json.loads(data(HERE / "independent.json"))
    assert result["status"] == "passed_diagnostic" and independent["stored_exact_reopen"]
    assert independent["result"] == file_id(HERE / "result.json")
    owner = Path(result["owned_directory"])
    assert owner.parent == Path(profile["scratch_parent"])
    assert owner.name.startswith("core038-resident161-storage-")
    assert not owner.is_symlink() and owner.is_dir()
    owner_meta = owner.stat()
    files = {}
    directories = {".": stat.S_IMODE(owner_meta.st_mode)}
    for folder, dirs, names in os.walk(owner, followlinks=False):
        assert not FORBIDDEN.intersection(dirs) and not FORBIDDEN.intersection(names)
        for name in sorted(dirs + names):
            path = Path(folder) / name
            rel = path.relative_to(owner).as_posix()
            meta = path.lstat()
            mode = stat.S_IMODE(meta.st_mode)
            assert meta.st_dev == owner_meta.st_dev and not stat.S_ISLNK(meta.st_mode)
            if stat.S_ISDIR(meta.st_mode):
                directories[rel] = mode
            else:
                assert stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1
                assert meta.st_size <= profile["maximum_file_bytes"]
                files[rel] = {**file_id(path), "mode":mode}
    total = sum(row["bytes"] for row in files.values())
    assert total < profile["maximum_owned_data_bytes"]
    archive = HERE / "closed-storage.tar.xz"
    with tarfile.open(archive, "x:xz", preset=1) as output:
        for name, mode in sorted(directories.items()):
            info = tarfile.TarInfo(name)
            info.type, info.mode = tarfile.DIRTYPE, mode
            output.addfile(info)
        for name, row in sorted(files.items()):
            info = tarfile.TarInfo(name)
            info.mode, info.size = row["mode"], row["bytes"]
            with (owner / name).open("rb") as stream:
                output.addfile(info, stream)
    observed_files, observed_dirs = {}, {}
    with tarfile.open(archive, "r:xz") as source:
        for entry in source:
            assert entry.name not in observed_files and entry.name not in observed_dirs
            if entry.isdir():
                observed_dirs[entry.name] = entry.mode
                continue
            assert entry.isfile() and entry.name in files
            digest = hashlib.sha256()
            count = 0
            with source.extractfile(entry) as stream:
                for block in iter(lambda: stream.read(1024**2), b""):
                    digest.update(block)
                    count += len(block)
            observed_files[entry.name] = {"mode":entry.mode, "bytes":count, "sha256":digest.hexdigest()}
    assert observed_files == files and observed_dirs == directories
    dump(HERE / "archive-manifest.json", {
        "format":"core038.resident161-closed-storage-archive.v1",
        "owner":str(owner), "owner_device":owner_meta.st_dev, "owner_inode":owner_meta.st_ino,
        "archive":file_id(archive), "record_count":len(files), "payload_bytes":total,
        "files":files, "directories":directories, "verified_roundtrip":True,
    })
    print(len(files), total, file_id(archive))


if __name__ == "__main__":
    main()
