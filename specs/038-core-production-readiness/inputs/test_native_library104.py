"""Driver controls with a fake compiler; fixtures grant no source/proof authority."""
import contextlib
import copy
import hashlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import native_library104 as m

BASE = None
ORIGINAL = m.read
GUARDED = m.guarded
TEMPLATE = json.loads(ORIGINAL(m.P/'native104-library001/plan.json'))
PROBE = ORIGINAL(m.F/'inputs/native_library104.rs').decode()
BLOCKS = {b.split('(')[0].split()[-1]: b+'\n'
          for b in PROBE.strip().split('\n\n')}


def fixture():
    options = dict(preset='Aeneas', mir='Promoted', include=['core::str', 'core::num'],
                   opaque=[], exclude=[], no_typecheck=False, no_normalize=False,
                   skip_borrowck=False, start_from=['crate::'+n for n in ['boundary', 'byte_view', 'first']])
    functions = []
    for name in ['as_bytes', 'is_char_boundary', 'boundary', 'byte_view', 'first']:
        local = name in BLOCKS
        prefix = ['native104probe'] if local else ['core', 'str']
        functions.append(dict(def_id=len(functions),
            item_meta=dict(name=[{'Ident': [p, 0]} for p in [*prefix, name]],
                is_local=local, has_errors=False, started_from=local,
                source_text=BLOCKS.get(name, 'unit fixture; not compiler output')),
            body={'Structured': {'unit_fixture_only': True}}))
    return dict(has_errors=False, translated=dict(options=options, fun_decls=functions))


class DriverControls(unittest.TestCase):
    def setUp(self):
        self.w = BASE/self._testMethodName
        self.calls = 0

    def run_driver(self, *, change=None, child_error=False, source_error=False,
                   plan_error=False, prepare=False, probe_error=False, red_error=False):
        data = fixture()
        if change:
            change(data)
        if not prepare:
            self.w.mkdir(mode=0o700)
            for name in m.NAMES:
                (self.w/name).write_bytes(ORIGINAL(m.F/'inputs'/name))
            plan = copy.deepcopy(TEMPLATE)
            plan['source_hashes'] = {n: m.sha(ORIGINAL(self.w/n)) for n in m.NAMES}
            old = str(m.P/'native104-library001')
            plan['argv'] = [x.replace(old, str(self.w)) for x in plan['argv']]
            (self.w/'plan.json').write_text(json.dumps(plan))
        else:
            plan = TEMPLATE

        def binding(p):
            p = Path(p)
            return p.parent == m.F/'inputs' and p.name.startswith('native-library104-binding')

        def reader(p):
            p = Path(p)
            if binding(p):
                digest = '0'*64 if plan_error else m.sha(ORIGINAL(self.w/'plan.json'))
                return json.dumps(dict(plan_sha256=digest)).encode()
            if source_error and p == m.F/'inputs'/m.NAMES[0]:
                return ORIGINAL(p)+b'\n'
            if red_error and p == m.E/'native-library104-red001.json':
                j = json.loads(ORIGINAL(p)); j['controls'] = []; return json.dumps(j).encode()
            return ORIGINAL(p)

        def guard(p):
            return GUARDED(self.w/'unit-binding.json' if binding(p) else p)

        def file_ref(p, *args):
            row = original_file_ref(p, *args)
            if probe_error and Path(p) == m.F/'inputs/native_library104.rs':
                row = dict(row, sha256='0'*64)
            return row

        def compiler(work, label, argv, env, **kwargs):
            self.calls += 1
            self.assertEqual(work, self.w)
            self.assertEqual(argv, plan['argv'])
            if child_error:
                raise RuntimeError('unit fake compiler failure')
            (work/'native104probe.llbc').write_text(json.dumps(data))
            return 0, b'', b''

        def guarded_run(sources, action):
            sources()
            action()
            sources()

        original_file_ref = m.checked_file
        original_sync = m.sync_retained

        def sync(files, parents):
            original_sync([guard(p) for p in files],
                          [self.w if Path(p) == m.F/'inputs' else p for p in parents])

        with patch.object(m, 'W', self.w), patch.object(m, 'read', reader), \
             patch.object(m, 'guarded', guard), patch.object(m, 'checked_file', file_ref), \
             patch.object(m, 'forecast', lambda: {'unit_fixture_only': True}), \
             patch.object(m, 'libraries', lambda: copy.deepcopy(plan['library_sources'])), \
             patch.object(m, 'checked_tool', lambda descriptor: None), \
             patch.object(m, 'sync_retained', sync), \
             patch.object(m, 'capture', compiler), patch.object(m, 'run_guarded', guarded_run), \
             patch.object(sys, 'argv', ['native_library104.py', 'prepare' if prepare else 'run']), \
             contextlib.redirect_stdout(io.StringIO()):
            m.main()
        return json.loads(ORIGINAL(self.w/'plan.json' if prepare else self.w/'result.json'))

    def rejected(self, **kwargs):
        with self.assertRaises((AssertionError, ValueError)):
            self.run_driver(**kwargs)
        result = json.loads(ORIGINAL(self.w/'result.json'))
        self.assertEqual(result['status'], 'actual_stdlib104_acquisition_not_completed')
        self.assertFalse(result['whole_product_complete'])

    def test_valid_metadata_fixture(self):
        self.assertEqual(self.run_driver()['status'], 'actual_stdlib104_required_bodies_acquired')
        self.assertEqual(self.calls, 1)

    def test_opaque_library(self):
        self.rejected(change=lambda j: j['translated']['fun_decls'][0].update(body={'Opaque': None}))

    def test_opaque_local_root(self):
        self.rejected(change=lambda j: j['translated']['fun_decls'][2].update(body={'Opaque': None}))

    def test_wrong_local_source(self):
        self.rejected(change=lambda j: j['translated']['fun_decls'][2]['item_meta'].update(source_text=BLOCKS['byte_view']))

    def test_empty_local_source(self):
        self.rejected(change=lambda j: j['translated']['fun_decls'][2]['item_meta'].update(source_text=''))

    def test_local_error(self):
        self.rejected(change=lambda j: j['translated']['fun_decls'][2]['item_meta'].update(has_errors=True))

    def test_missing_local_root(self):
        self.rejected(change=lambda j: j['translated']['fun_decls'].pop())

    def test_typecheck_off(self):
        self.rejected(change=lambda j: j['translated']['options'].update(no_typecheck=True))

    def test_borrowcheck_off(self):
        self.rejected(change=lambda j: j['translated']['options'].update(skip_borrowck=True))

    def test_normalization_off(self):
        self.rejected(change=lambda j: j['translated']['options'].update(no_normalize=True))

    def test_extra_opacity(self):
        self.rejected(change=lambda j: j['translated']['options'].update(opaque=['core::str']))

    def test_wrong_transparency(self):
        self.rejected(change=lambda j: j['translated']['options'].update(include=['core::str']))

    def test_wrong_mir(self):
        self.rejected(change=lambda j: j['translated']['options'].update(mir='Built'))

    def test_child_failure_persists(self):
        with self.assertRaisesRegex(RuntimeError, 'unit fake compiler failure'):
            self.run_driver(child_error=True)
        self.assertEqual(json.loads(ORIGINAL(self.w/'result.json'))['status'],
                         'actual_stdlib104_acquisition_not_completed')

    def test_source_guard_before_compiler(self):
        with self.assertRaises(AssertionError):
            self.run_driver(source_error=True)
        self.assertEqual(self.calls, 0)
        self.assertFalse((self.w/'result.json').exists())

    def test_plan_guard_before_compiler(self):
        with self.assertRaises(AssertionError):
            self.run_driver(plan_error=True)
        self.assertEqual(self.calls, 0)

    def test_prepare_probe_guard(self):
        with self.assertRaises(AssertionError):
            self.run_driver(prepare=True, probe_error=True)
        self.assertEqual(self.calls, 0)

    def test_prepare_red_guard(self):
        with self.assertRaises(AssertionError):
            self.run_driver(prepare=True, red_error=True)
        self.assertEqual(self.calls, 0)

    def test_prepare_exact_command(self):
        p = self.run_driver(prepare=True)
        argv = p['argv']
        for absent in ['--opaque', '--exclude', '--skip-borrow-check', '--no-typecheck', '--no-normalize']:
            self.assertNotIn(absent, argv)
        self.assertEqual(argv[-1], str(self.w/'native_library104.rs'))
        self.assertEqual([argv[i+1] for i, a in enumerate(argv) if a == '--include'], ['core::str', 'core::num'])
        self.assertEqual([argv[i+1] for i, a in enumerate(argv) if a == '--start-from'], ['crate::boundary', 'crate::byte_view', 'crate::first'])


if __name__ == '__main__':
    BASE = GUARDED(m.P/sys.argv[1])
    assert BASE.name.startswith('native104-driver-controls')
    BASE.mkdir(mode=0o700, exist_ok=False)
    unittest.main(argv=[sys.argv[0]], verbosity=2)
