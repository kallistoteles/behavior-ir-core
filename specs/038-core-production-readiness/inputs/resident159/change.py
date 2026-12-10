"""Prepare one exact immutable rendering per admitted module."""

import hashlib
import json
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).absolute().parent
PRIOR = Path("/dev/shm/core038-resident158")
BEFORE = Path("/dev/shm/core038-resident157")
ENDPOINT = Path("/dev/shm/core038-endpoint154-inputs")
CORE = "crates/behavior-core/src/"
MODULE = CORE + "semantic/module.rs"
ADMIT = CORE + "admit/typecheck.rs"
SERIALIZE = CORE + "serialize.rs"
AFFECTED = (MODULE, ADMIT, SERIALIZE)
PROTECTED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json"}
sys.path.insert(0, str(ENDPOINT))
from build_pair import file_ref


def once(source, old, updated):
    assert source.count(old) == 1, old
    return source.replace(old, updated)


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def fetch(path):
    request = urllib.request.Request(
        "https://api.github.com/repos/kallistoteles/behavior-ir-core/" + path,
        headers={"User-Agent": "core-qualification"},
    )
    with urllib.request.urlopen(request, timeout=15) as result:
        body = result.read(1024**2 + 1)
    assert len(body) <= 1024**2
    return json.loads(body)


def baseline():
    profile = json.loads((ROOT / "profile.json").read_bytes())
    native = fetch("git/commits/" + profile["base_commit"])
    assert native["sha"] == profile["base_commit"] and native["tree"]["sha"] == profile["base_tree"]
    return native


def edit(rel, text):
    if rel == MODULE:
        return once(text, "    pub(crate) store_schema: std::sync::OnceLock<crate::schema::StoreSchema>,",
                    """    pub(crate) store_schema: std::sync::OnceLock<crate::schema::StoreSchema>,
    /// Exact rendered wire for this immutable admitted module, including source metadata.
    pub(crate) wire_json: std::sync::OnceLock<Arc<str>>,""")
    if rel == ADMIT:
        return once(text, "        store_schema: std::sync::OnceLock::new(),",
                    """        store_schema: std::sync::OnceLock::new(),
        wire_json: std::sync::OnceLock::new(),""")
    assert rel == SERIALIZE
    return once(text, """    canonical::to_canonical_string(&to_wire_value(m)).unwrap_or_default()
}""", """    m.wire_json
        .get_or_init(|| {
            canonical::to_canonical_string(&to_wire_value(m))
                .unwrap_or_default()
                .into()
        })
        .as_ref()
        .to_owned()
}""")


def diagnostic(text):
    text = once(text, "pub fn to_wire_json(m: &Module) -> String {\n",
                """pub fn to_wire_json(m: &Module) -> String {
    RESIDENT159_WIRE.with(|cell| {
        let (calls, renders) = cell.get();
        cell.set((calls + 1, renders));
    });
""")
    text = once(text, ".get_or_init(|| {\n            canonical::to_canonical_string",
                """.get_or_init(|| {
            RESIDENT159_WIRE.with(|cell| {
                let (calls, renders) = cell.get();
                cell.set((calls, renders + 1));
            });
            canonical::to_canonical_string""")
    return text + """
thread_local! {
    static RESIDENT159_WIRE: std::cell::Cell<(u64, u64)> = const { std::cell::Cell::new((0, 0)) };
}
#[doc(hidden)]
pub fn resident159_wire() -> (u64, u64) {
    RESIDENT159_WIRE.with(std::cell::Cell::get)
}
"""


def main():
    native = baseline()
    compiler = json.loads((PRIOR / "build.json").read_bytes())
    fields = []
    for rel in AFFECTED:
        assert not PROTECTED.intersection(Path(rel).parts)
        path = PRIOR / "sources" / rel
        assert file_ref(path) == compiler["input_compiler_sources"][rel]
        data = path.read_bytes()
        blob = git_blob(data)
        exact = fetch("contents/" + rel + "?ref=" + native["sha"])
        assert exact["sha"] == blob and exact["size"] == len(data)
        output = ROOT / "candidate" / rel
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(edit(rel, data.decode()))
        fields.append({"path": rel, "base_blob": blob})
    (ROOT / "initial-binding.json").write_text(json.dumps({
        "base_commit": native["sha"], "base_tree": native["tree"]["sha"], "files": fields,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
