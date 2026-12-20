"""Recheck the combined lifecycle records and exact Journal and delivery bytes."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import tarfile
import tempfile

SUBJECT = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
           'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}
EXCLUDED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}
CLI = 'behavior-0.16.0-x86_64-linux-musl'
MODES = ('before-publication', 'after-publication')
CELLS = [[mode, count, 2] for count in (1, 8, 32, 128) for mode in MODES] + [[mode, 8, 256] for mode in MODES]


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


def extract(archive, manifest, directory):
    seen = set()
    with tarfile.open(archive, 'r:xz') as packed:
        for member in packed:
            relative = Path(member.name)
            assert member.isfile() and not relative.is_absolute() and '..' not in relative.parts
            assert not EXCLUDED.intersection(relative.parts)
            assert member.name not in seen and member.name in manifest['files']
            assert member.size == manifest['files'][member.name]['bytes'] <= 2 * 1024**2
            raw = packed.extractfile(member).read()
            assert binding(raw) == manifest['files'][member.name]
            seen.add(member.name)
            path = directory / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    assert seen == manifest['files'].keys()


def inspect_cell(folder, mode, count, population):
    case = folder / 'work/case'
    before = load(case / 'result.json')
    after = load(case / 'recovery.json')
    inventory = load(folder / 'journal-inventory.json')
    assert inventory['before'] == inventory['after']
    assert inventory['original'] == binding((case / 'result.json').read_bytes())
    assert inventory['recovery'] == binding((case / 'recovery.json').read_bytes())
    for name in ('exercise', 'restart'):
        receipt = load(folder / f'{name}-receipt.json')
        assert receipt['exit'] == 0 and receipt['stop'] is None
        assert receipt['stdout'] == binding((folder / f'{name}.stdout').read_bytes())
        assert receipt['stderr'] == binding((folder / f'{name}.stderr').read_bytes())

    assert before['mode'] == mode and before['prefix_count'] == count - 1 and before['population'] == population
    assert before['origin']['position'] == 0 and before['parent']['position'] == count - 1
    assert before['accepted_history']['position'] == count and before['head']['position'] == count + 1
    assert before['head'] == after['head'] and before['accepted_history'] == after['accepted_history']
    assert before['first']['parent'] == before['second']['parent'] == before['parent']
    assert before['successor']['parent'] == before['accepted_history']
    assert len({before[key]['worker'] for key in ('first', 'second', 'successor')}) == 3
    assert before['first_result']['outcome'] == 'backend_refusal'
    assert before['successor_result']['outcome'] == 'accepted'
    if mode == 'after-publication':
        assert before['accepted'] == 'first' and before['rejected'] == 'second'
        assert before['after_fault'] == before['accepted_history']
        assert before['second_result']['outcome'] == 'SESSION_HISTORY_MOVED'
        assert before['retry_result']['outcome'] == 'prior_acceptance'
        assert before['retry_result']['history'] == before['accepted_history']
        assert before['retry_result']['continuation_current'] is False
    else:
        assert before['accepted'] == 'second' and before['rejected'] == 'first'
        assert before['after_fault'] == before['parent']
        assert before['second_result']['outcome'] == 'accepted'
        assert before['retry_result']['outcome'] == 'state_conflict'
    assert before[before['accepted']]['response'] == before['accepted_reply']
    assert before['successor']['response'] == before['successor_reply']
    assert after['old_continuation_current'] is False and after['tip_continuation_current'] is True
    assert after['no_append'] is True and after['rejected'] == 'SESSION_OPERATION_CONFLICT'

    journal = case / 'journal'
    archived = {path.name: binding(path.read_bytes()) for path in journal.iterdir()}
    assert archived == inventory['before']
    entries = [load(journal / f'journal-{position:020}.json') for position in range(count + 2)]
    assert len([name for name in archived if name.startswith('journal-')]) == len(entries)
    products = [(f'prefix-{position:04}', row['history'], row['response'])
                for position, row in enumerate(before['prefix'], 1)]
    assert len(products) == count - 1
    products.extend(((before['accepted'], before['accepted_history'], before['accepted_reply']),
                     ('successor', before['head'], before['successor_reply'])))
    for position, (id_, history, response) in enumerate(products, 1):
        assert history['position'] == position
        event = entries[position]['record']
        previous = entries[position - 1]['head']
        current = entries[position]['head']
        assert event['position'] == position
        assert current['last_record'] == history['record'] and current['state_ref']['state'] == history['state']
        assert event['previous_record'] == previous['last_record'] and event['committed_on'] == previous['state_ref']
        assert event['result_state'] == current['state_ref']
        support = load(journal / f'operation-{id_}.json')
        assert support['operation_id'] == id_ and support['observation'] == response
        assert support['bundle'] == event['bundle']
        assert support['parent']['position'] == position - 1
        assert support['parent']['record'] == event['previous_record']

    generation_size = len(entries[0]['seed'])
    assert generation_size == population
    losing = load(journal / f"operation-{before['rejected']}.json")
    assert losing['parent'] == before['parent']
    assert losing['observation'] == before[before['rejected']]['response']
    assert losing['bundle'] != entries[count]['record']['bundle']
    files = case / 'deliveries'
    final_reply = before['accepted_reply'].encode()
    assert (files / 'partial.reply').read_bytes() == final_reply[:13]
    assert (files / 'flush-failed.reply').read_bytes() == final_reply
    assert (files / 'recovered.reply').read_bytes() == final_reply
    assert (files / 'successor.reply').read_text() == before['successor_reply']
    for id_, _, response in products[:count - 1]:
        assert (files / f'{id_}.reply').read_text() == response
    failures = after['delivery_failures']
    assert [row['file'] for row in failures] == ['partial.reply', 'flush-failed.reply']
    assert [row['failure'] for row in failures] == ['injected partial delivery write', 'injected final flush failure']
    assert [row['bytes'] for row in failures] == [13, len(final_reply)]

    for field in ('data_replay', 'behavior_replay'):
        replay = after[field]
        assert replay['ok'] is True and replay['checked'] == count + 1
    page = after['commands']
    assert page == before['commands'] and page['complete'] is True and page['next_after'] == before['head']
    assert page['after'] == before['origin']
    commands = page['items']
    assert len(commands) == len({row['command_occurrence_id'] for row in commands}) == 2 * (count + 1)
    for position, (one, two) in enumerate(zip(commands[::2], commands[1::2], strict=True), 1):
        assert (one['multiplicity_index'], two['multiplicity_index']) == (0, 1)
        assert one['intent'] == two['intent'] and one['history_position'] == two['history_position'] == position
        assert one['commit_record_hash'] == two['commit_record_hash'] == entries[position]['head']['last_record']
        assert one['store'] == two['store'] == before['origin']['store']

    return {'events': count + 1, 'command_occurrences': len(commands), 'journal_files': len(archived),
            'delivery_failures': len(failures), 'prefix_products': len(before['prefix']),
            'recovery_ns': after['recover_ns'], 'publish_fault_ns': before['first_result']['publish_ns'],
            'retry_ns': before['retry_result']['retry_ns'],
            'delivery_retry_ns': after['retry_delivery_ns']}


def inspect(root, manifest):
    assert manifest['source'] == SUBJECT
    build = load(root / 'build.json')
    release = load(root / 'release-status.json')
    assert build['subject'] == release['source'] == SUBJECT and release['status'] == 'passed'
    assert release['exit'] == 0 and build['release_receipt'] == binding((root / 'release-status.json').read_bytes())
    assert build['shell_profile'] == release['shell_profile']
    assert build['build_log'] == binding((root / 'build.log').read_bytes())
    for name, metadata in build['inputs'].items():
        assert binding((root / name).read_bytes()) == metadata
    frozen = load(root / 'matrix/freeze.json')
    report = load(root / 'matrix/result.json')
    assert frozen['subject'] == report['subject'] == SUBJECT
    assert frozen['endpoint'] == build['endpoint'] and frozen['order'] == CELLS
    assert frozen['driver'] == build['inputs']['campaign.py']
    assert report['freeze'] == binding((root / 'matrix/freeze.json').read_bytes())
    assert report['status'] == 'passed_exact_combined_lifecycle'
    assert len(report['cells']) == len(CELLS)
    checked = {}
    for index, (cell, (mode, count, population)) in enumerate(zip(report['cells'], CELLS, strict=True), 1):
        name = f'{index:02}-{mode}-{count}-{population}'
        assert cell == {'name': name, 'mode': mode, 'count': count, 'population': population}
        assert re.fullmatch(r'[0-9]{2}-[a-z0-9-]+', name)
        checked[name] = inspect_cell(root / 'matrix' / name, mode, count, population)
    return {
        'subject': SUBJECT, 'trials': checked,
        'verified_tip_events': sum(case['events'] for case in checked.values()),
        'command_occurrences': sum(case['command_occurrences'] for case in checked.values()),
        'failed_deliveries': sum(case['delivery_failures'] for case in checked.values()),
        'prefix_products': sum(case['prefix_products'] for case in checked.values()),
        'fresh_process_recoveries': len(checked),
    }


def verify(archive, manifest):
    assert binding(archive.read_bytes()) == manifest['archive']
    with tempfile.TemporaryDirectory(prefix='core-combined-lifecycle-') as name:
        target = Path(name)
        extract(archive, manifest, target)
        return inspect(target, manifest)


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, load(args.manifest)), indent=2))
