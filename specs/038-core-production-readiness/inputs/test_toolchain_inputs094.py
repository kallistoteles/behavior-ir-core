"""Dependency intake must retain its origin and ignore ambient Nix settings."""
import contextlib
import email.message
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request
import urllib.response

import cache_metadata094 as cache
import toolchain_metadata094 as metadata


class NixInputTests(unittest.TestCase):
    def test_expression_disables_implicit_user_overlays(self):
        self.assertIn('overlays = [];', metadata.EXPRESSION)

    def test_environment_is_identical_despite_hostile_inherited_settings(self):
        work = Path('/owned/work')
        temporary = Path('/owned/tmp')
        poison = dict(NIX_CONFIG='plugin-files = /untrusted/plugin.so',
                      NIX_PATH='nixpkgs-overlays=/untrusted/overlays',
                      NIXPKGS_CONFIG='/untrusted/config.nix',
                      NIX_USER_CONF_FILES='/untrusted/nix.conf',
                      NIX_REMOTE='daemon', LD_PRELOAD='/untrusted/library.so',
                      BASH_ENV='/untrusted/startup', NIX_TEST_UNKNOWN='inherited')
        with patch.dict(os.environ, {}, clear=True):
            clean = metadata.metadata_environment(work, temporary)
        with patch.dict(os.environ, poison, clear=True):
            hostile = metadata.metadata_environment(work, temporary)
        self.assertEqual(clean, hostile)
        for key in ['NIX_CONFIG', 'NIX_PATH', 'NIXPKGS_CONFIG']:
            self.assertEqual(hostile[key], '')
        self.assertEqual(hostile['NIX_USER_CONF_FILES'], '/dev/null')
        self.assertEqual(hostile['NIX_REMOTE'], 'local')
        self.assertEqual(hostile['TMPDIR'], str(temporary))
        self.assertEqual(hostile['NIX_STATE_DIR'], str(work / 'nix-state'))
        for key in ['HOME', 'LD_PRELOAD', 'BASH_ENV', 'NIX_TEST_UNKNOWN']:
            self.assertNotIn(key, hostile)

    def test_tool_binding_detects_alias_retargeting_even_for_identical_payloads(self):
        with tempfile.TemporaryDirectory(dir=metadata.P / 'tmp', prefix='tool094-') as name:
            root = Path(name)
            first = root / 'first'
            second = root / 'second'
            first.write_bytes(b'identical tool bytes')
            second.write_bytes(first.read_bytes())
            alias = root / 'nix-instantiate'
            alias.symlink_to(first)
            references = metadata.tool_references([alias])
            metadata.verify_tool_references(references)
            alias.unlink()
            alias.symlink_to(second)
            with self.assertRaises(ValueError):
                metadata.verify_tool_references(references)

    def test_tool_binding_detects_payload_changes_and_missing_alias(self):
        with tempfile.TemporaryDirectory(dir=metadata.P / 'tmp', prefix='tool094-') as name:
            root = Path(name)
            target = root / 'tool'
            target.write_bytes(b'original tool')
            alias = root / 'alias'
            alias.symlink_to(target)
            references = metadata.tool_references([alias])
            target.write_bytes(b'changed tool!')
            with self.assertRaises(ValueError):
                metadata.verify_tool_references(references)
            target.write_bytes(b'original tool')
            alias.unlink()
            with self.assertRaises((ValueError, FileNotFoundError)):
                metadata.verify_tool_references(references)

    @contextlib.contextmanager
    def controller(self):
        with tempfile.TemporaryDirectory(dir=metadata.P / 'tmp', prefix='nix094-') as name:
            work = Path(name)
            first = work / 'first'
            second = work / 'second'
            first.write_bytes(b'identical tool')
            second.write_bytes(first.read_bytes())
            nix = work / 'nix'
            invocation = work / 'nix-instantiate'
            nix.symlink_to(first)
            invocation.symlink_to(first)
            references = {str(path): dict(resolved=str(first), bytes=len(first.read_bytes()),
                          sha256=metadata.sha(first.read_bytes())) for path in [nix, invocation]}
            (work / 'metadata.nix').write_text(metadata.EXPRESSION)
            plan = dict(source_hashes={}, expression_sha256=metadata.sha(metadata.EXPRESSION.encode()),
                        nix_resolved=str(first), tool_sources={str(first): dict(bytes=len(first.read_bytes()),
                        sha256=metadata.sha(first.read_bytes()))}, tool_invocations=references,
                        native_baseline={}, scope='synthetic unit control')
            raw = (json.dumps(plan) + '\n').encode()
            (work / 'plan.json').write_bytes(raw)
            binding = json.dumps(dict(plan_sha256=metadata.sha(raw))).encode()
            original_read = metadata.read
            def bound_read(path):
                if path.parent == metadata.F / 'inputs' and path.name.startswith('toolchain-metadata094-binding'):
                    return binding
                return original_read(path)
            output = json.dumps(dict(system='x86_64-linux', packages=[{}] * 17)).encode()
            with (patch.object(metadata, 'W', work), patch.object(metadata, 'NIX', nix),
                  patch.object(metadata, 'NIX_INSTANTIATE', invocation, create=True),
                  patch.object(metadata, 'read', side_effect=bound_read),
                  patch.object(metadata, 'verify') as verify,
                  patch.object(metadata, 'capture', return_value=(0, output, b'')) as capture,
                  patch.object(metadata.sys, 'argv', ['toolchain_metadata094.py', 'run']),
                  contextlib.redirect_stdout(io.StringIO())):
                yield work, invocation, second, capture, verify

    def test_controller_passes_sanitized_environment_to_the_bound_invocation(self):
        with self.controller() as (work, invocation, second, capture, verify):
            with patch.dict(os.environ, {'NIX_CONFIG': 'plugin-files = /untrusted/plugin.so',
                                         'NIX_PATH': 'nixpkgs-overlays=/untrusted',
                                         'LD_PRELOAD': '/untrusted/preload.so'}, clear=True):
                metadata.main()
            argv, env = capture.call_args.args[2:4]
            self.assertEqual(argv[0], str(invocation))
            self.assertEqual(env.get('NIX_CONFIG'), '')
            self.assertEqual(env.get('NIX_PATH'), '')
            self.assertNotIn('LD_PRELOAD', env)
            self.assertEqual(verify.call_count, 2)

    def test_controller_refuses_retargeted_invocation_before_capture(self):
        with self.controller() as (work, invocation, second, capture, verify):
            invocation.unlink()
            invocation.symlink_to(second)
            with self.assertRaises(ValueError):
                metadata.main()
            capture.assert_not_called()


class CacheOriginTests(unittest.TestCase):
    url = 'https://cache.nixos.org/' + '0' * 32 + '.narinfo'

    @contextlib.contextmanager
    def intake(self, transport, *, max_file=16384, max_total=49152, requests=None):
        """Run the actual controller with real urllib handlers and synthetic HTTPS."""
        with tempfile.TemporaryDirectory(dir=cache.P / 'tmp', prefix='cache094-') as name:
            root = Path(name)
            work = root / 'intake'
            parent = root / 'parent'
            work.mkdir()
            parent.mkdir()
            parent_bytes = b'{"fixture":true}\n'
            (parent / 'metadata.json').write_bytes(parent_bytes)
            plan = dict(source_hashes={}, metadata_sha256=cache.sha(parent_bytes),
                        requests=requests or [dict(name='ocaml', store_path='/nix/store/fixture', url=self.url)],
                        max_file_bytes=max_file, max_total_bytes=max_total,
                        native_baseline={}, scope='synthetic unit control')
            raw = (json.dumps(plan) + '\n').encode()
            (work / 'plan.json').write_bytes(raw)
            binding = json.dumps(dict(plan_sha256=cache.sha(raw))).encode()
            original_read = cache.read
            def bound_read(path):
                if path.parent == cache.F / 'inputs' and path.name.startswith('cache-metadata094-binding'):
                    return binding
                return original_read(path)
            with (patch.object(cache, 'W', work), patch.object(cache, 'PARENT', parent),
                  patch.object(cache, 'read', side_effect=bound_read),
                  patch.object(cache, 'verify') as verify,
                  patch.object(cache.sys, 'argv', ['cache_metadata094.py', 'run']),
                  patch.object(urllib.request, '_opener', None),
                  patch.object(urllib.request.HTTPSHandler, 'https_open', new=transport),
                  contextlib.redirect_stdout(io.StringIO())):
                yield work, verify

    @staticmethod
    def response(request, status, body, location=None):
        headers = email.message.Message()
        if location is not None:
            headers['Location'] = location
        response = urllib.response.addinfourl(io.BytesIO(body), headers, request.full_url, status)
        response.msg = str(status)
        return response

    def test_success_and_same_origin_not_found_retain_exact_bytes(self):
        for code in [200, 404]:
            calls = []
            def transport(handler, request):
                calls.append(request.full_url)
                return self.response(request, code, b'exact metadata\n')
            with self.subTest(code=code), self.intake(transport) as (work, verify):
                cache.main()
                self.assertEqual((work / 'ocaml.narinfo').read_bytes(), b'exact metadata\n')
                result = json.loads((work / 'result.json').read_bytes())
                self.assertEqual(result['rows'][0]['status'], code)
                self.assertEqual(result['rows'][0]['sha256'], hashlib.sha256(b'exact metadata\n').hexdigest())
                self.assertEqual(calls, [self.url])
                self.assertEqual(verify.call_count, 2)

    def test_redirect_is_rejected_before_following_even_if_target_returns_error(self):
        for target in ['https://elsewhere.invalid/metadata', self.url + '?changed']:
            for terminal_status in [200, 404]:
                calls = []
                def transport(handler, request):
                    calls.append(request.full_url)
                    if len(calls) == 1:
                        return self.response(request, 302, b'redirect', target)
                    return self.response(request, terminal_status, b'off-origin body')
                with self.subTest(target=target, terminal_status=terminal_status):
                    with self.intake(transport) as (work, verify):
                        with self.assertRaises(ValueError):
                            cache.main()
                        self.assertEqual(calls, [self.url])
                        self.assertFalse((work / 'ocaml.narinfo').exists())
                        self.assertFalse((work / 'result.json').exists())
                        self.assertEqual(verify.call_count, 2)

    def test_error_response_with_changed_url_is_rejected_before_body_read(self):
        class TrackedBody(io.BytesIO):
            read_calls = 0
            def read(self, *args):
                self.read_calls += 1
                return super().read(*args)
        body = TrackedBody(b'off-origin error')
        error = urllib.error.HTTPError('https://elsewhere.invalid/metadata', 404,
                                       'Not found', email.message.Message(), body)
        def transport(handler, request):
            raise error
        with self.intake(transport) as (work, verify):
            with self.assertRaises(ValueError):
                cache.main()
            self.assertEqual(body.read_calls, 0)
            self.assertFalse((work / 'ocaml.narinfo').exists())
            self.assertFalse((work / 'result.json').exists())
            self.assertEqual(verify.call_count, 2)

    def test_success_response_with_changed_url_is_rejected(self):
        def transport(handler, request):
            response = self.response(request, 200, b'off-origin success')
            response.url = 'https://elsewhere.invalid/metadata'
            return response
        with self.intake(transport) as (work, verify):
            with self.assertRaises(ValueError):
                cache.main()
            self.assertFalse((work / 'ocaml.narinfo').exists())
            self.assertEqual(verify.call_count, 2)

    def test_file_and_total_bounds_reject_before_retaining_body(self):
        for file_bound, total_bound in [(16, 49152), (16384, 16)]:
            def transport(handler, request):
                return self.response(request, 200, b'x' * 17)
            with self.subTest(file_bound=file_bound, total_bound=total_bound):
                with self.intake(transport, max_file=file_bound, max_total=total_bound) as (work, verify):
                    with self.assertRaises(ValueError):
                        cache.main()
                    self.assertFalse((work / 'ocaml.narinfo').exists())
                    self.assertFalse((work / 'result.json').exists())
                    self.assertEqual(verify.call_count, 2)

    def test_total_bound_accumulates_across_individually_permitted_responses(self):
        second = self.url.replace('0' * 32, '1' * 32)
        requests = [dict(name=name, store_path='/nix/store/fixture', url=url)
                    for name, url in [('ocaml', self.url), ('dune_3', second)]]
        calls = []
        def transport(handler, request):
            calls.append(request.full_url)
            return self.response(request, 200, b'x' * 10)
        with self.intake(transport, max_file=16, max_total=15, requests=requests) as (work, verify):
            with self.assertRaises(ValueError):
                cache.main()
            self.assertEqual(calls, [self.url, second])
            self.assertEqual((work / 'ocaml.narinfo').read_bytes(), b'x' * 10)
            self.assertFalse((work / 'dune_3.narinfo').exists())
            self.assertFalse((work / 'result.json').exists())
            self.assertEqual(verify.call_count, 2)


if __name__ == '__main__':
    unittest.main()
