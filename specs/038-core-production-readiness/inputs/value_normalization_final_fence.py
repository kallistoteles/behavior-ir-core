"""Final current-source and complete published-payload check; no release authority."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify
from phase_profile_logic import require_closed
from endpoint_retain import digest

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
require_closed(load(E / 'value-normalization-publish001/receipt.json'),
               load(E / 'value-normalization-publish001-source-after.json'), {0})
quality = load(E / 'current-native-quality-017.json')
refs = verify(R, E, quality['files_manifest'])
parent = load(E / 'value-normalization-endpoint-build001-subject.json')['git_commit']
subprocess.run(['git', 'diff', '--exit-code', '--no-ext-diff', parent, '--',
    'crates', 'scripts', 'consumer', 'tests', 'schema', '.github', 'api', '.cargo',
    'ARCHITECTURE.md', 'README.md', 'rustfmt.toml', '.rustfmt.toml',
    'rust-toolchain.toml', 'Cargo.toml', 'Cargo.lock', 'docs/production.md'], cwd=R, check=True)
out = guarded(E / 'value-normalization-pilot-001')
with gzip.GzipFile(fileobj=io.BytesIO(read(out / 'manifest.json.gz'))) as stream:
    raw = stream.read(32 * 1024**2 + 1)
assert len(raw) <= 32 * 1024**2
assert raw == read(P / 'value-normalization-retention001/manifest.json')
manifest = json.loads(raw)
assert digest(out / 'inputs.tar.xz') == (manifest['archive_bytes'], manifest['archive_sha256'])
assert manifest['archive_sha256'] == '4a134f58514e4e4d57fa223958d952300187d5d5e09ceaa2ee3137e38f1d264c'
with tarfile.open(out / 'inputs.tar.xz', 'r:xz') as tar:
    assert tar.getnames() == [row['name'] for row in manifest['members']]
    for row in manifest['members']:
        with tar.extractfile(row['name']) as stream:
            value = stream.read(32 * 1024**2 + 1)
        assert (len(value), sha(value)) == (row['bytes'], row['sha256'])
for row in manifest['entries']:
    path = Path(row['path'])
    assert not any(part in {'parameters.bin', 'compression_prover_key.bin'} for part in path.parts)
    assert path != P / 'native-typing-mir001/core.mir'
    assert not (len(path.parts) >= 3 and path.parts[1:3] == ('proc', '2217256'))
    assert digest(path) == (row['bytes'], row['sha256'])
assert digest(E / 'endpoint-locality-pilot-001/inputs.tar.xz')[1] == manifest['baseline_archive_sha256']
comparison = load(E / 'value-normalization-endpoint-cost-001.json')
assert comparison['all_originals_identical'] and comparison['both_actual_restarts_exact_without_append']
assert len(comparison['identical_original_files']) == 420
result = {'format': 'core038.value-normalization-final-fence.v1',
          'native_source_manifest': quality['files_manifest'], 'native_inputs_rechecked': len(refs),
          'native_bytes_equal_compiled_git_parent': parent, 'published_archive_sha256': manifest['archive_sha256'],
          'published_payloads_rechecked': len(manifest['members']), 'original_paths_rechecked': len(manifest['entries']),
          'published_baseline_imports': len(manifest['published_baseline_imports']),
          'identical_original_files': 420, 'both_actual_restarts_exact_without_append': True,
          'whole_product_complete': False,
          'scope': 'Actual filesystem/native Git subject, complete published standard archive/gzip/member identities and original source/product files. Prior complete native/catalogue/codec and endpoint checks are retained. This is no native/compiler/library/heap refinement, all-language/Safety, latency/lifecycle or release acceptance.'}
target = guarded(E / 'value-normalization-final-fence-001.json')
assert not target.exists()
target.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
