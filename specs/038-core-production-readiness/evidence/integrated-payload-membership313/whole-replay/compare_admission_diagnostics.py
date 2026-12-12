"""Count original translation diagnostics without the repeated error wrappers."""

from collections import Counter
import json
from pathlib import Path
import re
import sys


ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')
ERROR = re.compile(r'^\[Error\] (.*)$', re.M)
OWNER = re.compile(r"^Name pattern: '(.*)'$", re.M)
SOURCE = re.compile(r'^Source: (.*)$', re.M)


def diagnostics(path):
    log = ANSI.sub('', path.read_text())
    entries = list(ERROR.finditer(log))
    results = []
    for number, entry in enumerate(entries):
        message = entry[1]
        if message.startswith('Could not translate the '):
            continue
        start = entry.end()
        end = next((other.start() for other in entries[number+1:]
                    if not other[1].startswith('Could not translate the ')), len(log))
        result = {
            'message': message,
            'owners': list(dict.fromkeys(OWNER.findall(log[start:end]))),
            'source': list(dict.fromkeys(SOURCE.findall(log[start:end]))),
        }
        assert result['owners'] and result['source'], result
        results.append(result)
    return results


def grouped(rows):
    def family(row):
        [owner] = row['owners']
        for prefix in ('behavior_core::admit::', 'behavior_core::semantic::'):
            if owner.startswith(prefix):
                return prefix + owner.removeprefix(prefix).split('::', 1)[0]
        return owner.split('::{',1)[0]
    return Counter(family(row) for row in rows)


def main(old, current):
    previous, actual = diagnostics(old), diagnostics(current)
    def keys(rows):
        return Counter((row['message'], tuple(row['owners'])) for row in rows)
    result = {'previous_count':len(previous),'count':len(actual),'families':grouped(actual),
              'removed':list((keys(previous)-keys(actual)).elements()),
              'added':list((keys(actual)-keys(previous)).elements()),'diagnostics':actual}
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
