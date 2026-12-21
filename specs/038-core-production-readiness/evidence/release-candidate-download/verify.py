"""Verify and optionally smoke-test the downloadable Core 038 candidate package."""

import argparse
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import struct
import subprocess
import sys
import tarfile
import tempfile

PACKAGE = 'behavior-0.16.0-x86_64-linux-musl'
CORPUS = 'behavior-conformance-0.16.0.tar.gz'
MANIFEST = 'release-manifest.json'
SUMS = 'SHA256SUMS'
FILES = {PACKAGE, CORPUS, MANIFEST, SUMS}
SOURCE = {'commit': '5d4e3c5a577e9419ea7337163afbbe7a9889e3ef',
          'tree': '3071b6b162bee496eb075737a2b9c31be7c64d3d'}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


def package_members(raw, index):
    require(index['source'] == SOURCE and index['status'] == 'candidate', 'unexpected release subject')
    require(binding(raw) == index['archive'], 'candidate archive differs from the published manifest')
    files = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:xz') as tar:
        for member in tar:
            name = member.name
            require(member.isfile() and name in FILES and name not in files, 'unexpected release archive member')
            require(member.size == index['files'][name]['bytes'], f'wrong size for {name}')
            require(member.mode == (0o755 if name == PACKAGE else 0o644), f'unexpected mode for {name}')
            content = tar.extractfile(member).read()
            require(binding(content) == index['files'][name], f'wrong digest for {name}')
            files[name] = content
    require(set(files) == FILES, 'incomplete candidate package')
    return files


def candidate_files(files, trusted_manifest, trusted_sums):
    require(set(files) == FILES, 'unexpected file set')
    require(files[MANIFEST] == trusted_manifest, 'packaged release manifest differs from the published original')
    require(files[SUMS] == trusted_sums, 'packaged checksums differ from the published original')
    manifest = json.loads(trusted_manifest)
    require(manifest['commit'] == SOURCE['commit'] and manifest['release'] == '0.16.0', 'wrong source commit or release')
    sums = {}
    for line in trusted_sums.decode().splitlines():
        digest, name = line.split('  ', 1)
        require(name not in sums, f'duplicate checksum for {name}')
        sums[name] = digest
    identities = {name: binding(files[name])['sha256'] for name in FILES - {SUMS}}
    require(sums == identities, 'candidate files differ from original checksums')
    artifacts = manifest['artifacts']
    require(len(artifacts) == 2 and {item['file']: item['sha256'] for item in artifacts}
            == {name: identities[name] for name in (PACKAGE, CORPUS)}, 'asset digests disagree with the release manifest')
    return manifest


def static_x86_64(raw):
    require(raw[:7] == b'\x7fELF\x02\x01\x01' and len(raw) >= 64, 'the executable is not a little-endian 64-bit ELF')
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', raw)
    require(header[2] == 62, 'the executable is not x86-64')
    offset, entry_size, count = header[5], header[9], header[10]
    require(entry_size == 56 and 0 < count <= 64 and offset + entry_size * count <= len(raw),
            'invalid ELF program-header range')
    types = {struct.unpack_from('<I', raw, offset + index * entry_size)[0] for index in range(count)}
    require(1 in types and 3 not in types, 'executable requires a dynamic interpreter')


def extract_corpus(raw, corpus):
    corpus.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as tar:
        for member in tar:
            relative = PurePosixPath(member.name)
            require(member.isfile() and not relative.is_absolute() and '..' not in relative.parts
                    and member.name == '/'.join(relative.parts), 'invalid member in the bound conformance archive')
            require(relative == PurePosixPath('README.md') or relative.is_relative_to('schema')
                    or relative.is_relative_to('tests/fixtures'), 'unexpected path in the conformance archive')
            path = corpus.joinpath(*relative.parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(tar.extractfile(member).read())


def command(args, work, exit_code=0):
    process = subprocess.run(args, cwd=work, env={'PATH': '/nonexistent'},
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=100)
    require(process.returncode == exit_code and not process.stderr, f'{args[1]} exited {process.returncode}')
    return process.stdout


def smoke(files, work):
    cli = work / PACKAGE
    cli.write_bytes(files[PACKAGE])
    cli.chmod(0o700)
    static_x86_64(files[PACKAGE])
    corpus = work / 'corpus'
    extract_corpus(files[CORPUS], corpus)
    outside = work / 'outside'
    outside.mkdir()
    engine = json.loads(command([cli, 'engine-info'], outside))
    require(engine == json.loads(files[MANIFEST])['versions'], 'runtime metadata differs from release manifest')
    module = corpus / 'tests/fixtures/wire/valid/invoice.json'
    request = load(corpus / 'tests/fixtures/requests/discount_breaks_invariant.json')
    request['facts'] = {'universe': [
        {'entity': 'Invoice', 'members': [request['state']['invoice']]},
        {'entity': 'User', 'members': []},
    ]}
    request_file = outside / 'request.json'
    request_file.write_text(json.dumps(request))
    require(json.loads(command([cli, 'admit', module], outside))['ok'] is True, 'packaged admission failed')
    result_path = outside / 'result.json'
    result_path.write_bytes(command([cli, 'eval', module, request_file], outside, 1))
    result = load(result_path)
    require(result['result'] == 'DENY' and result['reasons'][0]['code'] == 'INVARIANT_VIOLATED',
            'wrong packaged inference')
    require(json.loads(command([cli, 'replay', module, result_path], outside)) == {'matches': True},
            'packaged decision failed replay')
    script = corpus / 'tests/fixtures/bindings/current/check.py'
    result = command([Path(sys.executable).absolute(), '-B', script, '--root', corpus,
                      '--cli', cli, '--output', work / 'results'], outside)
    calls = load(work / 'results/execution.json')['commands']
    summary = json.loads(result)
    require(len(summary['cases']) == 10 and sum(row['stage'].endswith('.replay') for row in calls) == 20,
            'unexpected packaged corpus')
    return {'executable_without_dynamic_interpreter': True, 'packaged_admit_evaluate_replay': True,
            'packaged_complete_cases': len(summary['cases']), 'packaged_replays': 20,
            'packaged_cli_calls': len(calls), 'corpus_files': sum(path.is_file() for path in corpus.rglob('*')),
            'record_summary': summary}


def verify(archive, index, manifest, sums):
    files = package_members(archive, index)
    candidate_files(files, manifest, sums)
    with tempfile.TemporaryDirectory(prefix='core038-downloaded-release-') as name:
        return {'source': SOURCE, 'archive': binding(archive), 'files': index['files'],
                'smoke': smoke(files, Path(name))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--index', type=Path, required=True)
    parser.add_argument('--published-manifest', type=Path, required=True)
    parser.add_argument('--published-checksums', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = verify(args.archive.read_bytes(), load(args.index),
                        args.published_manifest.read_bytes(), args.published_checksums.read_bytes())
    except (OSError, ValueError, KeyError, tarfile.TarError, subprocess.SubprocessError) as error:
        parser.exit(1, f'candidate verification failed: {error}\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
