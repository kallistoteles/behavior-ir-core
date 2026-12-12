"""Verify the exact source-bound complete lifecycle extraction and native checks."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.lifecycle450.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage450.tar.xz.part{number:02}"
        part = (root / item["name"]).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == item["binding"]
        payload.extend(part)
    assert binding(payload) == index["archive"] and len(payload) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            assert member.isfile() and member.size <= 32 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def check_translation(files, stage, label, roots, expected):
    def read(name):
        return json.loads(files[f"{stage}/{name}"])

    report = read("result.json")
    scope = read("scope.json")
    build = read("whole-acquisition-receipt.json")
    convert = read(label + "-receipt.json")
    source = read("source-before.json")
    assert source["parent_commit"] == report["source"]["parent_commit"]
    assert source["tree"] == build["input_tree"] == report["source"]["tree"]
    assert source["tree"] == read("composition.json")["tree"]
    assert scope["source"] == report["source"]
    assert read("source-after.json") == {**report["source"], "unchanged": True}
    assert build["exit"] == 0 and not build["stop"] and not convert["stop"]
    for stream in ("stdout", "stderr"):
        assert convert[stream] == binding(files[f"{stage}/{label}.{stream}"])
        assert build[stream] == binding(files[f"{stage}/whole-acquisition.{stream}"])
    ir_bytes = files[f"{stage}/{label}.llbc"]
    assert build["intermediate"] == report["input"] == binding(ir_bytes)
    assert all(flag in convert["argv"] for flag in ("-strict-joins", "-warnings-as-errors"))
    ir = json.loads(ir_bytes)
    assert ir["has_errors"] is False
    declarations = ir["translated"]
    options = declarations["options"]
    assert options["start_from"] == roots == scope["start_from"]
    assert options["opaque"] == scope["explicit_opaque_items"]
    assert options["include"] == options["exclude"] == []
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    actual = ["::".join(token["Ident"][0] for token in item["item_meta"]["name"] if "Ident" in token)
              for item in declarations["fun_decls"] if item and item["item_meta"]["started_from"]]
    assert sorted(actual) == sorted(name.replace("crate::", "behavior_core::", 1) for name in roots)
    relpath = "crates/behavior-core/src/admit/typecheck.rs"
    [admission] = [item for item in declarations["files"] if item and item["crate_name"] == "behavior_core"
                   and item["name"].get("Local") == relpath]
    assert binding(admission["contents"].encode()) == source["files"][relpath]
    assert report["exit"] == convert["exit"] == expected["exit"]
    if report["exit"] == 0:
        assert report["products"] and "Funs.lean" in report["products"]
        products = {name.split("/")[-1]: binding(data) for name, data in files.items()
                    if name.startswith(f"{stage}/generated/")}
        assert products == report["products"]
    else:
        assert report["products"] == {}
        errors = files[f"{stage}/{label}.stdout"]
        for marker in expected["markers"]:
            assert marker.encode() in errors
    return report["source"]["tree"]


def check_native(files):
    def read(name):
        return json.loads(files["native/" + name])

    native = read("lifecycle-native.json")
    tree = native["composition"]["tree"]
    for name, left, right, count, receipt in (
        ("complete admission", "parent-lifecycle-admission.log", "candidate-lifecycle-admission.log", 150,
         native["observations"]["candidate"]["run"]),
        ("removal", "reference-removal.log", "candidate-removal.log", 6, native["removed_branch_observations"]),
        ("identity diagnostic", "reference-creation-identity.log", "candidate-creation-identity.log", 9,
         native["creation_identity_observations"]),
        ("lifecycle identity", "release-lifecycle-identity.jsonl", "candidate-lifecycle-identity.jsonl", 184,
         native["lifecycle_identity_observations"]),
    ):
        baseline, candidate = [files["native/" + item] for item in (left, right)]
        assert baseline == candidate and len(candidate.splitlines()) == count, name
        assert receipt["exit"] == 0 and receipt["log"] == binding(candidate), name
    runs = native["observations"]
    assert runs["parent"]["binary"] != runs["candidate"]["binary"]
    baseline = files["native/parent-lifecycle-admission.log"]
    assert runs["parent"]["run"]["exit"] == 0 and runs["parent"]["run"]["log"] == binding(baseline)
    assert native["corpus"] == binding(files["native/lifecycle-corpus.json"])
    boundary = files["native/candidate-identity-boundary.jsonl"]
    assert boundary == files["native/parent-identity-boundary.jsonl"] and len(boundary.splitlines()) == 10
    for (name, codes), raw in zip(read("identity-boundary-result.json").items(), boundary.splitlines(), strict=True):
        errors = json.loads(json.loads(raw)["text_admission"]["report"])["errors"]
        assert codes == [error["code"] for error in errors]
        assert ("RESERVED_NAME" in codes) == (name == "id")
    observed = files["native/candidate-creation-identity.log"]
    diagnostics = {row["path"]: json.loads(row["text_admission"]["report"])["errors"]
                   for row in map(json.loads, observed.splitlines())}
    assert len(diagnostics) == 9 and diagnostics == read("creation-identity-expected.json")
    identity = read("frozen-identity-result.json")
    assert identity["observations"]["release"]["run"]["log"] == binding(files["native/release-lifecycle-identity.jsonl"])
    assert identity["corpus"] == binding(files["native/frozen-identity-corpus.json"])
    tests = files["native/existing-tests.log"]
    assert native["existing_tests"]["exit"] == 0 and native["existing_tests"]["log"] == binding(tests)
    assert re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored", tests, re.M) == [b"5", b"3", b"3"]
    build = files["native/native-build.log"]
    assert native["build"]["exit"] == 0 and native["build"]["log"] == binding(build)
    events = [json.loads(line) for line in build.splitlines() if line.startswith(b"{")]
    [core] = [event for event in events if event.get("reason") == "compiler-artifact" and
              event["target"]["name"] == "behavior_core" and any(path.endswith(".rlib") for path in event["filenames"])]
    assert core["fresh"] is False
    return {"tree": tree, "admission_observations": 175, "lifecycle_identity_observations": 184, "existing_tests": 11}


def check_targeted(files, name, tree, count):
    report = json.loads(files[f'native/{name}-result.json'])
    frozen = json.loads(files['native/frozen-identity-result.json'])
    native = json.loads(files['native/lifecycle-native.json'])
    assert report['reference_tree'] == frozen['release_tree'] == '6380aa7156439f62404ac45faeab2ddeb52e4929'
    assert report['candidate_tree'] == tree and report['cases'] == count
    assert report['inputs'] == binding(files[f'native/{name}-corpus.json'])
    expected_data = files[f'native/{name}-expected.json']
    expected = json.loads(expected_data)
    observed = files[f'native/candidate-{name}.jsonl']
    assert observed == files[f'native/release-{name}.jsonl'] and len(observed.splitlines()) == count == len(expected)
    assert report['arms']['release']['binary'] == frozen['observations']['release']['executable']
    assert report['arms']['candidate']['binary'] != report['arms']['release']['binary']
    assert report['arms']['candidate']['run']['argv'][0] == native['lifecycle_identity_link']['argv'][-1]
    for arm in ('release', 'candidate'):
        run = report['arms'][arm]['run']
        assert run['exit'] == 0 and run['log'] == binding(observed)
    for row in map(json.loads, observed.splitlines()):
        case = expected[row['path']]
        if name == 'error-buffer':
            if case:
                assert json.loads(row['refusal'])['errors'] == case
            else:
                [action] = row['actions']
                assert len(action['creates']) == 1 and not action['removes']
        elif case['failure']:
            [error] = json.loads(row['refusal'])['errors']
            assert error['code'] == 'LIFECYCLE_CONFLICT' and error['loc']['line'] == case['failure']['line']
            assert case['failure']['message_part'] in error['message']
        else:
            [entry] = [item for item in row['actions'] if item['name'] == case['action']]
            assert len(entry['creates']) == case['creates'] and len(entry['removes']) == case['removes']
    if name == 'error-buffer':
        assert report['diagnostics'] == sum(map(len, expected.values())) == 26 and report['admitted'] == 2
    else:
        assert report['expected'] == binding(expected_data)
    return count


def check_native_stage(files, stage, tree, conflict_scan=False):
    prefix = f'native{stage}/'
    aliases = {'native/' + name[len(prefix):]: data for name, data in files.items() if name.startswith(prefix)}
    aliases.update({name: data for name, data in files.items() if name.startswith('native/')})
    checked = check_native(aliases)
    assert checked['tree'] == tree
    checked['error_buffer_cases'] = check_targeted(aliases, 'error-buffer', tree, 17)
    if conflict_scan:
        checked['conflict_scan_cases'] = check_targeted(aliases, 'conflict-scan', tree, 6)
    return checked


def check_boundaries(files, stage, label, expected):
    frozen = files[f'stage{stage}/{label}.llbc']
    ir = json.loads(frozen)['translated']
    for path in expected:
        [actual] = [row for row in ir['fun_decls'] if row and
                    [part['Ident'][0] for part in row['item_meta']['name'] if 'Ident' in part] == path]
        assert actual['body'] == actual['item_meta']['opacity'] == 'Opaque'
    roots = [['behavior_core', 'admit', 'typecheck', name] for name in (
        'lifecycle', 'admit_lifecycle_entry', 'repeats_creation', 'repeats_removal', 'already_updated')]
    for path in roots:
        [actual] = [row for row in ir['fun_decls'] if row and
                    [part['Ident'][0] for part in row['item_meta']['name'] if 'Ident' in part] == path]
        assert actual['item_meta']['opacity'] == 'Transparent' and isinstance(actual['body'], dict)
    generated = files[f'stage{stage}/generated/Funs.lean']
    for definition in (b'def admit.typecheck.lifecycle', b'def admit.typecheck.lifecycle_loop.body',
                       b'def admit.typecheck.admit_lifecycle_entry', b'def admit.typecheck.repeats_creation',
                       b'def admit.typecheck.repeats_removal', b'def admit.typecheck.already_updated'):
        assert b'\n' + definition + b'\n' in generated


def check_lean(files, folder, module, final_exit):
    source = f'{folder}/project/{module}/'
    stage = int(module.removeprefix('Lifecycle'))
    generated = f'stage{stage}/generated/'
    for name in ('Types', 'FunsExternal', 'Funs'):
        template = name + '_Template' if name.endswith('External') else name
        assert files[source + name + '.lean'] == files[generated + template + '.lean']
    models = files[generated + 'TypesExternal_Template.lean']
    for original, model in (
        ('axiom serde_json.map.Map (K : Type _) (V : Type _) : Type',
         'structure serde_json.map.Map (K : Type u) (V : Type v) where\n  entries : List (K × V)'),
        ('axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type',
         'structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n  entries : List (K × V)'),
    ):
        assert models.count(original.encode()) == 1
        models = models.replace(original.encode(), model.encode())
    assert files[source + 'TypesExternal.lean'] == models
    for name, code in (('TypesExternal', 0), ('Types', 0), ('FunsExternal', 0), ('Funs', final_exit)):
        stem = f'{folder}/logs/{module}-{name}'
        run = json.loads(files[stem + '.json'])
        assert run['exit'] == code and run['source'] == binding(files[source + name + '.lean'])
        assert run['log'] == binding(files[stem + '.log'])
    return final_exit


def verify(root):
    files = unpack(root)
    roots = ['crate::admit::typecheck::lifecycle']
    all_source = check_translation(files, 'stage446', 'Lifecycle446', roots, {'exit': 0})
    boundaries = [['behavior_core', 'admit', 'typecheck', 'expr'], ['behavior_core', 'pretty', 'text']]
    check_boundaries(files, 446, 'Lifecycle446', boundaries)
    assert b'digest.core_api.wrapper.CoreWrapper.digest' in files['lean449/logs/Lifecycle446-Funs.log']
    assert b'Unknown constant `behavior_core.semantic.types.Type.Insts.CoreFmtDisplay`' in files['lean449/logs/Lifecycle446-Funs.log']
    scoped = check_translation(files, 'stage448', 'Lifecycle448', roots, {'exit': 0})
    assert scoped == all_source
    extended = boundaries + [['behavior_core', 'semantic', 'types', 'fmt'],
                             ['behavior_core', 'admit', 'hash', 'sha256_chunks']]
    check_boundaries(files, 448, 'Lifecycle448', extended)
    captured = json.loads(files['stage448/opaque-declarations.json'])
    assert [row['path'] for row in captured] == extended and all(row['body'] == 'Opaque' for row in captured)
    lean_after = files['lean451/logs/Lifecycle448-Funs.log']
    assert b'digest.core_api.wrapper.CoreWrapper.digest' not in lean_after
    assert b'Unknown constant `behavior_core.semantic.types.Type.Insts.CoreFmtDisplay`' not in lean_after
    assert b'Unknown constant `behavior_core.semantic.value.Value.Insts.CoreCloneClone`' in lean_after
    assert b'clone_exprs_loop' in lean_after and b'to be monotone' in lean_after
    native = check_native_stage(files, 447, all_source, conflict_scan=True)
    assert json.loads(files['native447/preflight-retry.json'])['first_exit'] == 128
    return {'translated_tree': all_source, 'baseline_lean_exit': check_lean(files, 'lean449', 'Lifecycle446', 1),
            'scoped_lean_exit': check_lean(files, 'lean451', 'Lifecycle448', 1), 'native': native}


if __name__ == '__main__':
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
