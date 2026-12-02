"""Compile the complete private Rust variant and observe public admission."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from endpoint_baseline import executable_digest
from wire_variant_bridge import verify_variant

root, _ = verify_variant('wire055mut001', 'mutant')
name = sys.argv[1]
assert re.fullmatch('wire-native-control[0-9]+', name)
work = guarded(P / name)
work.mkdir(mode=0o700, exist_ok=False)
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
quality = json.loads(read(F / 'evidence/current-native-quality-017.json'))
tools = json.loads(read(F / 'inputs/tools.json'))
for app in quality['compiled_applications']:
    assert executable_digest(Path(app['path'])) == app['sha256']
for tool in ['cargo', 'rustc', 'cc']:
    row = tools['native'][tool]
    assert executable_digest(Path(row['path']).resolve()) == row['sha256']
env = dict(os.environ)
env.update(CARGO_TARGET_DIR=str(P / 'target'), CARGO_HOME=str(P / 'cargo-home'),
           CARGO_BUILD_JOBS='1', CARGO_INCREMENTAL='0', CARGO_NET_OFFLINE='true',
           RUSTC=tools['native']['rustc']['path'])


def call(label, argv, codes={0}, cwd=R):
    child = subprocess.run(list(map(str, argv)), cwd=cwd, env=env, capture_output=True, timeout=600)
    assert max(len(child.stdout), len(child.stderr)) <= 32 * 1024**2
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(work / (label + '.' + channel + '.txt')).write_bytes(raw)
    guarded(work / (label + '.command.json')).write_text(json.dumps(dict(argv=list(map(str, argv)), exit_code=child.returncode)) + '\n')
    assert child.returncode in codes, (label, child.returncode)
    return child


build = call('build', [tools['native']['cargo']['path'], 'build', '--manifest-path', root / 'Cargo.toml',
                       '--package', 'behavior-core', '--lib', '--locked', '--offline', '--message-format=json'], cwd=root)
artifacts = [json.loads(line) for line in build.stdout.splitlines()]
libraries = []
for crate in ['behavior_core']:
    selected = [row for row in artifacts if row.get('reason') == 'compiler-artifact' and row['target']['name'] == crate]
    assert len(selected) == 1 and selected[0]['manifest_path'] == str(root / 'crates/behavior-core/Cargo.toml')
    found = [filename for row in artifacts if row.get('reason') == 'compiler-artifact' and row['target']['name'] == crate
             for filename in row['filenames'] if filename.endswith('.rlib')]
    assert len(set(found)) == 1, (crate, found)
    path = guarded(Path(found[0]))
    assert path == P / 'target/debug/libbehavior_core.rlib' or path.parent == P / 'target/debug/deps'
    libraries.append(dict(crate=crate, path=str(path), sha256=executable_digest(path)))
loc = lambda line: dict(file='wire-classifier.json', line=line)
wire = dict(ir_version='0.8', enums=[], nominals=[dict(name='N', underlying=dict(t='bool'), ops=['add'], loc=loc(5))],
            entities=[dict(name='Holder', loc=loc(19), fields=[dict(name='value', type=dict(t='nominal', name='N'), loc=loc(20))])],
            derived=[], invariants=[], constraints=[], actions=[], reads=[], commands=[])
guarded(work / 'request.json').write_text(json.dumps(wire) + '\n')
main = guarded(work / 'main.rs')
main.write_text('fn main() { let raw = std::fs::read_to_string(std::env::args().nth(1).unwrap()).unwrap(); '
                'println!("{}", behavior_core::admission_report(&raw).to_json_string()); }\n')
binary = guarded(work / 'probe.exe')
argv = [tools['native']['rustc']['path'], '--edition=2024', '--crate-name', 'wire_native_control',
        '-C', 'opt-level=1', '-C', 'debug-assertions=yes', '-C', 'overflow-checks=yes',
        '-C', 'linker=' + tools['native']['cc']['path'], '-L', 'dependency=' + str(P / 'target/debug/deps')]
for row in libraries:
    argv += ['--extern', row['crate'] + '=' + row['path']]
call('compile', argv + [main, '-o', binary])
application = next(app for app in quality['compiled_applications'] if app['path'].endswith('/behavior'))
baseline = call('baseline', [application['path'], 'admit', work / 'request.json'], {2})
mutant = call('mutant', [binary, work / 'request.json'])
original, changed = json.loads(baseline.stdout), json.loads(mutant.stdout)
assert not baseline.stderr and not mutant.stderr
assert original == dict(ok=False, errors=[
    dict(code='TYPE_MISMATCH', message='operations on `N` require a numeric underlying type', loc=loc(5)),
    dict(code='UNKNOWN_TYPE', message='unknown nominal type `N`', loc=loc(20))], evaluation_order=[], items={}), original
assert changed['ok'] is True and changed['errors'] == [] and 'nominal:N' in changed['items'], changed
verify_variant('wire055mut001', 'mutant')
for app in quality['compiled_applications']:
    assert executable_digest(Path(app['path'])) == app['sha256']
result = dict(baseline_rejects=True, actual_rust_mutant_incorrectly_accepts=True,
              private_binary_sha256=executable_digest(binary), libraries=libraries,
              production_applications_unchanged=True, native_correspondence='unestablished', whole_product_complete=False)
guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
