"""Reconcile the composed admission tree, exact native checks, and translation diagnostics."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import re

ROOT = Path(__file__).absolute().parent
BASELINE = ROOT.parent / "integrated268/publication/audit.json"


def load(name):
    return json.loads((ROOT / name).read_bytes())


def clean(name):
    return re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", (ROOT / name).read_text())


def diagnostics(stdout, stderr):
    primary = []
    for block in re.split(r"^\[Error\] ", stdout, flags=re.M)[1:]:
        heading = block.splitlines()[0]
        reported_owners = re.findall(r"^Name pattern: '(.*)'$", block, re.M)
        if "because of previous error" in heading:
            if primary:
                for owner in reported_owners:
                    if owner not in primary[-1]["owners"]:
                        primary[-1]["owners"].append(owner)
        else:
            primary.append({"message": heading, "owners": reported_owners,
                            "source": re.findall(r"^Source: (.+)$", block, re.M)})
    loops = re.findall(r"^\[Error\] Ignoring the body of '(.+)' because of previous error", stdout, re.M)
    groups = re.findall(r"^# Group (\d+):\n((?:(?!^# Group \d+:|^\[Error\] ).*\n)*)", stdout, re.M)
    progress = {}
    for phase in ("Applied prepasses", "Translated globals", "Translated opaque functions", "Translated transparent functions"):
        samples = re.findall(phase + r":.*?(\d+)/(\d+)", stderr)
        if samples:
            progress[phase] = [int(value) for value in samples[-1]]
    owner_families = Counter()
    for record in primary:
        if record["owners"]:
            owner_families["::".join(record["owners"][0].split("::")[:3])] += 1
    return {"progress": progress, "primary_diagnostics": primary, "loop_owners": loops,
            "mixed_groups": [{"number": int(number), "members": members.splitlines()} for number, members in groups],
            "owner_families": owner_families, "terminal_exception": re.findall(r"^Fatal error: (.+)$", stderr, re.M)}


def main():
    composition = load("composition.json")
    before = json.loads(BASELINE.read_bytes())
    assert before["result"]["source"]["tree"] == composition["typed_parent"]
    capture = load("whole-acquisition-receipt.json")
    translation = load("whole269-receipt.json")
    result = load("result.json")
    assert capture["exit"] == 0 and capture["stop"] is None and capture["input_tree"] == composition["tree"]
    assert translation["exit"] == result["exit"] and translation["stop"] is None
    assert result["input"] == capture["intermediate"]
    with (ROOT / "whole269.llbc").open("rb") as file:
        assert file_digest(file, "sha256").hexdigest() == result["input"]["sha256"]
    native = load("native-typing.json")
    admission = load("admission-observations.json")
    coverage = load("extended-coverage.json")
    assert native["variant"] == admission["variant"] == coverage["variant"] == composition
    assert not result["products"] or translation["exit"] == 0
    after = diagnostics(clean("whole269.stdout"), clean("whole269.stderr"))
    summary = {"composition": composition, "acquisition": capture, "translation": translation, "emission": result,
               "typing_variant": {key: before[key] for key in ("progress", "loop_owners", "mixed_groups")},
               "composed": after, "native": native, "admission": admission, "coverage": coverage}
    (ROOT / "composition-diagnostic.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"exit": result["exit"], "products": len(result["products"]), "progress": after["progress"],
                      "loops": len(after["loop_owners"]), "mixed_groups": len(after["mixed_groups"]),
                      "primary": len(after["primary_diagnostics"]), "owner_families": after["owner_families"]}))


if __name__ == "__main__":
    main()
