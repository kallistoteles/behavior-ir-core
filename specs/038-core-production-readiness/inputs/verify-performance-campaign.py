"""Check the frozen deployment selection against the kit and published receipts."""

import argparse
import ast
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile

SPEC = Path(__file__).resolve().parents[1]
FIELDS = ('host_label', 'mount', 'kernel', 'cpu_model', 'worker_cpu', 'controller_cpus', 'p95_ns', 'latency')


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def checked_file(root, pinned):
    raw = (root / pinned['path']).read_bytes()
    check(binding(raw) == {key: pinned[key] for key in ('bytes', 'sha256')},
          f"Binding differs for {pinned['path']}")
    return raw


def kit_members(raw, expected):
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:xz') as tar:
        members = {member.name: member for member in tar.getmembers()}
        check(len(members) == len(tar.getmembers())
              and set(members) == {'qualification-kit/' + name for name in expected},
              'Kit file inventory differs')
        result = {}
        for name, pin in expected.items():
            entry = members['qualification-kit/' + name]
            check(entry.isfile(), f'Unexpected kit entry type for {name}')
            content = tar.extractfile(entry).read()
            check(binding(content) == pin, f'Kit file differs for {name}')
            result[name] = content
    return result


def guest_receipts(root, selection):
    archives = {}
    output = {}
    for case, pinned in selection['observed_guest_environments'].items():
        archive = pinned['archive']
        if archive not in archives:
            manifest = json.loads((root / pinned['manifest']).read_bytes())
            check(manifest['source'] == selection['subject'] and manifest['endpoint'] == selection['endpoint'],
                  'Guest archive uses a different build')
            raw = checked_file(root, {'path': archive, **manifest['archive']})
            archives[archive] = (manifest, raw)
        manifest, raw = archives[archive]
        path = pinned['member']
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r:xz') as tar:
            check(tar.getmember(path).isfile(), 'Invalid guest review member')
            raw = tar.extractfile(path).read()
        check(binding(raw) == manifest['files'][path] == pinned['receipt'], 'Guest receipt identity differs')
        review = json.loads(raw)
        check(review['source'] == selection['subject'] and review['endpoint'] == selection['endpoint'],
              'Guest review uses a different build')
        check(all(pinned[key] == review[key] for key in FIELDS), 'Guest measurements differ from their receipt')
        check(pinned['diagnostic_guest_only'] is True, 'Guest receipt must keep its diagnostic scope')
        output[case] = review['latency']
    return output


def verify(root, document):
    selection = document['selected_release_campaign']
    check('kit_manifest' in selection, 'Select the current kit and its manifest')
    manifest = json.loads(checked_file(root, selection['kit_manifest']))
    check(selection['subject'] == manifest['source'], 'Selected source differs from the kit')
    check(selection['endpoint'] == manifest['endpoint'] == manifest['files']['endpoint'],
          'Selected endpoint differs from the kit')
    check({key: selection['kit'][key] for key in ('bytes', 'sha256')} == manifest['archive'],
          'Selected archive differs from the kit')
    members = kit_members(checked_file(root, selection['kit']), manifest['files'])
    release = json.loads(checked_file(root, selection['release_manifest']))
    check(release['commit'] == selection['subject']['commit'], 'Release package uses a different source')
    endpoint = json.loads(members['endpoint.json'])
    profile = json.loads(members['profile-template.json'])
    check({key: endpoint[key] for key in ('commit', 'tree')} == selection['subject']
          and profile['candidate'] == endpoint['commit'] and profile['runtime_tree'] == endpoint['tree']
          and endpoint['endpoint'] == selection['endpoint'], 'Runner build identity differs')
    check(selection['profile']['runner_profile'] == manifest['files']['profile-template.json'],
          'Selected runner profile differs')
    check(all(value == manifest['files'][key] for key, value in selection['runners'].items()),
          'Selected runner files differ')

    profiles = selection['profile']
    check(profiles['completion'] == 'LegacySync', 'Selected completion differs')
    original = json.loads(members['performance-contract.json'])
    limit = profile['targets_ns']['p95']
    for contract in (document, original):
        check(contract['statistics'] == original['statistics']
              and contract['statistics']['p95_limit_ns'] == limit, 'Frozen latency threshold differs')
        check(contract['original_products'] == original['original_products'], 'All eight original products must agree')
        check(contract['lifecycle'] == original['lifecycle'], 'Original lifecycle workload differs')
    check(selection['scope']['p95_limit_ns'] == limit
          and selection['scope']['require_all_eight_original_observations'] is True, 'Selected acceptance scope differs')
    prefixes = selection['lifecycle_prefixes']
    check(prefixes['operations_after_establishment'] == original['lifecycle']['operation_counts']
          and prefixes['exact_original_reply_and_no_append'] is True, 'Lifecycle prefixes differ')

    trials = selection['resident_trials']
    cells = [trial['cell'] for trial in trials]
    check(profile['schedule'] == [[cell, 'candidate'] for cell in cells], 'Frozen trial order differs')
    check([index for index, trial in enumerate(trials) if trial['latency_acceptance']] == [1, 2, 3, 4, 5],
          'Frozen latency trials differ')
    freeze = json.loads(members['qualify191/freeze.json'])
    for trial in trials:
        original_cell = freeze['cells'][trial['cell']]
        config = [trial[key] for key in ('population', 'initial_history', 'warmup', 'measured')]
        wanted = trial['expected_products']
        expected_path = f"qualify191/expected/{trial['cell']}.json"
        pin = binding(members[expected_path])
        check(config == original_cell['config'], 'Frozen trial parameters differ')
        check(wanted['file'] == expected_path and
              {key: wanted[key] for key in ('bytes', 'sha256')} == pin == original_cell['manifest'],
              'Frozen original products differ')
        check(len(json.loads(members[expected_path])) == wanted['entries'], 'Frozen product count differs')

    for name, wanted in selection['reviewers'].items():
        check(binding((root / name).read_bytes()) == wanted, f'Reviewer differs for {name}')
    [host_reviewer] = [name for name in selection['reviewers'] if name.endswith('/verify_host_run.py')]
    check(selection['reviewers'][host_reviewer]['sha256'] == manifest['reviewer_sha256'], 'Host reviewer differs')
    verifier = ast.parse((root / host_reviewer).read_bytes())
    pins = {}
    for node in verifier.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            key = node.targets[0].id
            if key in {'SOURCE', 'PINS', 'REVISED_RUNTIME_PINS', 'SCHEDULE', 'PREFIXES', 'LIMIT_NS'}:
                pins[key] = ast.literal_eval(node.value)
    check(pins['SOURCE'] == selection['subject'] and list(pins['SCHEDULE']) == cells
          and list(pins['PREFIXES']) == prefixes['operations_after_establishment']
          and pins['LIMIT_NS'] == limit, 'Host reviewer acceptance scope differs')
    check(all(value == manifest['files'][key]['sha256']
              for key, value in (pins['PINS'] | pins['REVISED_RUNTIME_PINS']).items()),
          'Host reviewer is pinned to different kit files')

    guests = guest_receipts(root, selection)
    return {
        'subject': selection['subject'], 'endpoint': selection['endpoint'],
        'p95_limit_ns': limit, 'resident_trials': cells,
        'lifecycle_prefixes': prefixes['operations_after_establishment'],
        'original_products': original['original_products']['keys'],
        'controlled_guest_latency': guests,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--contract', type=Path, default=SPEC / 'inputs/performance.json')
    args = parser.parse_args()
    try:
        doc = json.loads(args.contract.read_bytes())
        result = verify(SPEC, doc)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f'Performance selection could not be verified. {error}\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
