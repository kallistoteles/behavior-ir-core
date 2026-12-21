"""Check saved Journal recovery results against independently prepared originals."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys

EVENT = re.compile(r'journal-([0-9]{20})\.json')
ID = re.compile(r'[a-zA-Z0-9_-]{1,128}')
SUPPORT = re.compile(r'operation-([a-zA-Z0-9_-]{1,128})\.json')
STAGING = re.compile(r'journal-stage-[0-9]+-[0-9]+\.tmp')
SHA = re.compile(r'[0-9a-f]{64}')
IDENTITY = re.compile(r'sha256:[0-9a-f]{64}')
EXACT_SOURCE = re.compile(r'[0-9a-f]{40}')
MAX_ENTRY = 32 * 1024**2


def require(condition, message):
    if not condition:
        raise ValueError(message)


def closed(data, fields):
    require(isinstance(data, dict) and set(data) == set(fields.split()), f'expected fields: {fields}')
    return data


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'duplicate JSON key {key}')
        result[key] = value
    return result


def load(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_object)


def matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def binding(data, label):
    closed(data, 'bytes sha256')
    require(type(data['bytes']) is int and data['bytes'] >= 0 and matches(SHA, data['sha256']),
            f'invalid byte binding for {label}')


def file_binding(path):
    require(path.is_file() and not path.is_symlink(), f'not a regular file: {path}')
    with path.open('rb') as stream:
        return {'bytes': path.stat().st_size, 'sha256': file_digest(stream, 'sha256').hexdigest()}


def capture_inventory(directory):
    require(directory.is_dir() and not directory.is_symlink(), 'Journal snapshot must be a directory')
    result = {}
    for path in sorted(directory.iterdir()):
        name = path.name
        if name == 'writer.lock' or matches(STAGING, name):
            require(path.is_file() and not path.is_symlink(), f'not a regular file: {path}')
            continue
        require(matches(EVENT, name) or matches(SUPPORT, name), f'unexpected Journal file: {name}')
        require(0 < path.lstat().st_size <= MAX_ENTRY, f'entry out of bounds: {name}')
        result[name] = file_binding(path)
    inventory(result)
    return result


def inventory(data):
    require(isinstance(data, dict), 'inventory must be a JSON object')
    for name, value in data.items():
        require(matches(EVENT, name) or matches(SUPPORT, name), f'unexpected Journal file: {name}')
        binding(value, name)
        require(0 < value['bytes'] <= MAX_ENTRY, f'entry out of bounds: {name}')
    return data


def history(data):
    closed(data, 'format store state position record')
    require(data['format'] == 'behavior.history_ref.v1', 'unexpected history format')
    require(all(matches(IDENTITY, data[key]) for key in ('store', 'state', 'record')),
            'invalid full history identity')
    require(type(data['position']) is int and 0 <= data['position'] <= 2**64 - 1,
            'invalid history position')
    return data


def source(data):
    closed(data, 'commit tree')
    require(all(matches(EXACT_SOURCE, data[key]) for key in ('commit', 'tree')),
            'invalid candidate commit/tree pair')
    return data


def positions(files, final_position):
    items = sorted(int(match[1]) for name in files if (match := EVENT.fullmatch(name)))
    require(items == list(range(len(items))) and len(items) == final_position + 1,
            'reference Journal positions are not contiguous')


def review(expected, observed):
    closed(expected, 'source kind operation_id origin parent head initial complete original_reply')
    closed(observed, 'source acknowledged initial recovered head reply')
    require(source(expected['source']) == source(observed['source']), 'recovery candidate differs')
    require(type(observed['acknowledged']) is bool, 'expected explicit successful acknowledgement flag')
    before, complete = (inventory(expected[key]) for key in ('initial', 'complete'))
    observed_before, after = (inventory(observed[key]) for key in ('initial', 'recovered'))
    kind = expected['kind']
    operation = expected['operation_id']
    origin, head = (history(expected[key]) for key in ('origin', 'head'))
    parent = expected['parent']
    require(origin['position'] == 0 and origin['store'] == head['store'], 'invalid reference origin')
    reply = expected['original_reply']
    additions = set()
    if kind == 'creation':
        require(operation is None and parent is None and not before and head == origin,
                'creation must start empty and publish its origin')
        require(reply is None, 'creation uses its full returned origin as the original result')
    else:
        require(kind in ('action', 'migration', 'observation') and matches(ID, operation),
                'invalid reference operation')
        parent = history(parent)
        require(parent['store'] == origin['store'] and (parent['position'] > 0 or parent == origin),
                'parent does not belong to the independently expected origin')
        require(head['position'] == parent['position'] + (kind != 'observation'),
                'reference history publishes an unexpected number of events')
        require((head == parent) == (kind == 'observation'), 'reference event/observation mismatch')
        if kind != 'observation':
            require(head['record'] != parent['record'], 'reference event repeats its parent identity')
        positions(before, parent['position'])
        additions.add('operation-' + operation + '.json')
        binding(reply, 'original reply')
    if kind != 'observation':
        additions.add(f"journal-{head['position']:020}.json")
    positions(complete, head['position'])
    require(not (additions & before.keys()) and complete.keys() == before.keys() | additions
            and all(complete[key] == value for key, value in before.items()),
            'reference adds unexpected files or changes the original prefix')

    if observed_before == complete:
        outcome = 'accepted'
    elif observed_before == before:
        outcome = 'absent'
    elif kind in ('action', 'migration'):
        support = 'operation-' + operation + '.json'
        require(observed_before == (before | {support: complete[support]}),
                'initial Journal differs from all allowed states')
        outcome = 'support-only'
    else:
        raise ValueError('initial Journal differs from all allowed states')
    require(not observed['acknowledged'] or outcome == 'accepted',
            'an acknowledged publication or retained response was lost')
    published = outcome != 'absent'
    if observed['head'] is not None:
        history(observed['head'])
    if observed['reply'] is not None:
        binding(observed['reply'], 'recovered reply')
    require(after == (complete if published else before), 'recovery changed the expected Journal files')
    require(observed['head'] == (head if published else parent), 'recovery returned a different full head')
    require(observed['reply'] == (reply if published else None), 'recovery returned different original bytes')
    return {'outcome': outcome, 'events_appended_on_retry': int(outcome == 'support-only'),
            'full_head': observed['head'], 'original_reply': observed['reply']}


def review_snapshots(expected, metadata, before, recovered, reply):
    observed = {
        **closed(metadata, 'source acknowledged head'),
        'initial': capture_inventory(before),
        'recovered': capture_inventory(recovered),
        'reply': file_binding(reply) if reply is not None else None,
    }
    return review(expected, observed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    capture = commands.add_parser('inventory', help='record a quiesced Journal snapshot')
    capture.add_argument('directory', type=Path)
    capture_file = commands.add_parser('file', help='bind a retained response as bytes')
    capture_file.add_argument('file', type=Path)
    check = commands.add_parser('review', help='validate an offline recovery receipt')
    check.add_argument('expected', type=Path)
    check.add_argument('observed', type=Path)
    snapshots = commands.add_parser('review-snapshots', help='review captured Journal files and the recovered reply')
    snapshots.add_argument('expected', type=Path)
    snapshots.add_argument('metadata', type=Path, help='observed source, acknowledgement and recovered head')
    snapshots.add_argument('before', type=Path, help='saved Journal before the recovery attempt')
    snapshots.add_argument('recovered', type=Path, help='saved Journal after the recovery attempt')
    snapshots.add_argument('--reply', type=Path, help='actual recovered reply file, when present')
    args = parser.parse_args()
    try:
        if args.command == 'inventory':
            result = capture_inventory(args.directory)
        elif args.command == 'file':
            result = file_binding(args.file)
        elif args.command == 'review-snapshots':
            result = review_snapshots(load(args.expected), load(args.metadata), args.before, args.recovered, args.reply)
        else:
            result = review(load(args.expected), load(args.observed))
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
