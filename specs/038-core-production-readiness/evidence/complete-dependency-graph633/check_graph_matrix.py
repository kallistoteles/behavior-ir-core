"""Read the four-vertex observations against an independent ordered graph model."""

import hashlib
import json
from pathlib import Path


VERTICES = tuple(range(4))
LABELS = "abcd"


def neighbors(mask):
    return tuple(tuple(target for target in VERTICES if mask & (1 << (4 * vertex + target)))
                 for vertex in VERTICES)


def cycle_from(edges, start, covered):
    waiting = [(start,)]
    seen = set()
    while waiting:
        path, *remaining = waiting
        children = edges[path[-1]]
        if start in children:
            return path
        fresh = [child for child in children if child not in covered and child not in path and child not in seen]
        waiting = [path + (child,) for child in fresh] + remaining
        seen.update(fresh)
    return None


def chosen_cycles(edges):
    covered = set()
    for first in VERTICES:
        if first not in covered and (path := cycle_from(edges, first, covered)) is not None:
            yield path
            covered.update(path)


def order(edges):
    remaining = set(VERTICES)
    answer = []
    while remaining:
        choices = [key for key in remaining if not remaining.intersection(edges[key])]
        if not choices:
            return None
        next_key = min(choices)
        answer.append(LABELS[next_key])
        remaining.remove(next_key)
    return answer


def location(key):
    return {"file": "derived.ir", "line": 11 + key}


def refusal(path):
    closed = (*path, path[0])
    return {"code": "CYCLE", "loc": location(path[0]), "related_locs": [location(key) for key in path],
            "message": "derived values form a cycle: " + " → ".join(LABELS[key] for key in closed)}


def check(raw):
    observed = raw.splitlines()
    assert len(observed) == 1 << 16
    acyclic = 0
    diagnostics = 0
    for mask, line in enumerate(observed):
        edges = neighbors(mask)
        selected = order(edges)
        paths = list(chosen_cycles(edges))
        assert (selected is None) == bool(paths), (mask, selected, paths)
        report = json.loads(line)
        if selected is None:
            expect = {"ok": False, "errors": [refusal(path) for path in paths], "evaluation_order": [], "items": {}}
            assert report == expect, (mask, report, expect)
            if len(paths) > 1:
                assert len(set(vertex for path in paths for vertex in path)) == sum(map(len, paths))
            diagnostics += len(paths)
        else:
            assert report["ok"] and report["errors"] == [] and report["evaluation_order"] == selected, (mask, report, selected)
            assert {f"derived:{label}" for label in LABELS} == set(report["items"])
            acyclic += 1
    assert acyclic == 543
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "graphs": len(observed),
            "acyclic": acyclic, "cyclic": len(observed) - acyclic, "diagnostics": diagnostics}


def main():
    here = Path(__file__).resolve().parent
    matrix = here.parents[1] / "integrated632/native/graph-observed.jsonl"
    result = check(matrix.read_bytes())
    with (here / "independent-graph-result.json").open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(f"Independent oracle matched {result['acyclic']} orders and {result['diagnostics']} exact cyclic diagnostics")


if __name__ == "__main__":
    main()
