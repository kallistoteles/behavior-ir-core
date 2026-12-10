"""Bind the real Stage 160 integration seams used by the storage comparison."""

import base64
import hashlib
import json
import urllib.request

from storage_probe import HERE, data, dump

API = "https://api.github.com/repos/kallistoteles/behavior-ir-core/"
PATHS = {
    "crates/behavior-store/src/journal.rs": (
        "pub struct JournalBackend", "fn read_document", "fn refresh(", "fn with_cache",
        "fn commit_record(", "fn publish_bytes(", "fn save_operation(", "fn save_migration_operation(",
    ),
    "crates/behavior-store/src/store/session.rs": (
        "pub fn retain_observation(", "pub fn commit_with_recovery(", "pub fn recover(",
    ),
    "crates/behavior-store/src/memory.rs": ("fn check_commit_product(", "fn commit_with_publication("),
    "crates/behavior-store/src/recovery.rs": ("pub trait RecoveryBackend", "pub trait MigrationRecoveryBackend"),
}
CONTRACT_REF = "d841ba2f0861d1bdb818acae933f823ef88737de"
CONTRACTS = {
    "specs/038-core-production-readiness/contracts/recovery.md": (
        "Session::commit_with_recovery binds one operation ID", "Operation data exists durably",
    ),
}


def fetch(path):
    request = urllib.request.Request(API + path, headers={"User-Agent":"core-qualification"})
    with urllib.request.urlopen(request, timeout=15) as result:
        body = result.read(1024**2 + 1)
    assert len(body) <= 1024**2
    return json.loads(body)


def main():
    profile = json.loads(data(HERE / "profile.json"))
    ref = profile["stage160_candidate"]
    commit = fetch("git/commits/" + ref)
    assert commit["sha"] == ref
    sources = []
    for path, anchors in {**PATHS, **CONTRACTS}.items():
        file_ref = ref if path in PATHS else CONTRACT_REF
        try:
            version = fetch("contents/" + path + "?ref=" + file_ref)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"Cannot bind exact source {path} at {file_ref}") from error
        assert version["encoding"] == "base64"
        raw = base64.b64decode("".join(version["content"].splitlines()), validate=True)
        git = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()
        assert len(raw) == version["size"] and git == version["sha"]
        lines = raw.decode().splitlines()
        positions = {}
        for key in anchors:
            [number] = [i for i, line in enumerate(lines, start=1) if key in line]
            positions[key] = number
        sources.append({"path":path, "commit":file_ref, "bytes":len(raw), "git_blob":git,
                        "sha256":hashlib.sha256(raw).hexdigest(), "anchors":positions})
    dump(HERE / "native-seam.json", {"format":"core038.resident161-native-seam.v1",
                                   "commit":ref, "tree":commit["tree"]["sha"], "sources":sources})


if __name__ == "__main__":
    main()
