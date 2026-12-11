#!/usr/bin/env python3
"""Fail-closed link retries against a real local HTTP/TLS server."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import ssl
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

import retry_link_check as checker


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    requests = []

    def do_GET(self):
        type(self).requests.append((self.path, self.request_version))
        count = sum(path == self.path for path, _ in type(self).requests)
        code = {'/gone': 404, '/removed': 410, '/redirect-gone': 302,
                '/limited': 429, '/forbidden': 403, '/redirect-apology': 302}.get(self.path, 200)
        if self.path == '/flaky' and count == 1:
            code = 429
        self.send_response(code)
        if code == 302:
            self.send_header('Location', '/apology' if self.path == '/redirect-apology' else '/gone')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def log_message(self, *args):
        pass


class RetryChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.origin = f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.report = Path(self.temp.name) / 'report.json'
        Handler.requests.clear()
        self.delay = patch.object(checker, 'sleep')
        self.sleep = self.delay.start()
        self.addCleanup(self.delay.stop)

    def write_report(self, url, status=None, cached=False):
        status = status or {'text': 'Network error: HTTP/2 protocol error'}
        errors = [{'url': url, 'status': status}]
        if cached:
            errors.append({'url': url, 'status': {'text': 'Error (cached)'}})
        data = {'total': len(errors), 'successful': 0, 'excludes': 0,
                'errors': len(errors), 'timeouts': 0,
                'error_map': {'article.html': errors}, 'timeout_map': {}}
        self.report.write_text(json.dumps(data))
        return data

    def test_http2_error_and_its_cached_duplicate_require_a_real_success(self):
        self.write_report(self.origin + '/ok', cached=True)
        self.assertEqual(checker.verify(self.report, 2), 0)
        self.assertEqual(Handler.requests, [('/ok', 'HTTP/1.1')])

    def test_rate_limit_is_retried_but_not_accepted(self):
        self.write_report(self.origin + '/flaky', {'code': 429, 'text': 'HTTP 429'})
        self.assertEqual(checker.verify(self.report, 2), 0)
        self.assertEqual(len(Handler.requests), 2)
        Handler.requests.clear()
        self.write_report(self.origin + '/limited', {'code': 429, 'text': 'HTTP 429'})
        self.assertEqual(checker.verify(self.report, 2), 1)
        self.assertEqual(len(Handler.requests), 2)
        self.sleep.assert_any_call(60)

    def test_404_410_and_redirect_to_404_fail_after_transport_fallback(self):
        for path in ['/gone', '/removed', '/redirect-gone']:
            with self.subTest(path=path):
                self.write_report(self.origin + path)
                self.assertEqual(checker.verify(self.report, 2), 1)

    def test_original_404_and_cached_404_do_not_get_excused_as_transient(self):
        self.write_report(self.origin + '/ok', {'code': 404, 'text': '404 Not Found'}, cached=True)
        with patch.object(checker, 'recheck', side_effect=AssertionError('must not retry 404')):
            self.assertEqual(checker.verify(self.report, 2), 1)
        self.assertEqual(Handler.requests, [])

    def test_unknown_cached_failure_and_local_missing_file_fail(self):
        for url, status in [(self.origin + '/ok', {'text': 'Error (cached)'}),
                            ('file:///missing.html', {'text': 'Network error: missing file'})]:
            with self.subTest(url=url):
                self.write_report(url, status)
                self.assertEqual(checker.verify(self.report, 2), 1)
        self.assertEqual(Handler.requests, [])

    def test_incomplete_reports_and_cancelled_checks_fail(self):
        data = self.write_report(self.origin + '/ok')
        data['errors'] = 2
        self.report.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            checker.verify(self.report, 2)
        data['errors'] = 1
        data['total'] = 2
        self.report.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            checker.verify(self.report, 2)
        with self.assertRaises(ValueError):
            checker.verify(self.report, 143)

    def test_native_unsupported_count_is_not_mistaken_for_a_truncated_report(self):
        data = {'total': 4, 'successful': 1, 'excludes': 0, 'unsupported': 3,
                'unknown': 0, 'errors': 0, 'timeouts': 0, 'error_map': {}, 'timeout_map': {}}
        self.report.write_text(json.dumps(data))
        self.assertEqual(checker.verify(self.report, 0), 0)

    def redirected_404_report(self, path, target):
        url = self.origin + path
        data = self.write_report(url, {'code': 404, 'text': '404 Not Found'})
        data['error_map']['article.html'][0]['redirects'] = {
            'origin': url, 'redirects': [{'url': self.origin + target, 'code': 302}]}
        self.report.write_text(json.dumps(data))

    def test_redirected_reader_block_needs_real_200_at_original_content(self):
        self.redirected_404_report('/ok', '/apology')
        self.assertEqual(checker.verify(self.report, 2), 0)
        self.assertEqual(Handler.requests, [('/ok', 'HTTP/1.1')])

    def test_redirected_404_cannot_pass_with_403_or_a_200_error_page(self):
        for path, target in [('/redirect-gone', '/gone'), ('/forbidden', '/apology'),
                             ('/redirect-apology', '/apology')]:
            with self.subTest(path=path):
                self.redirected_404_report(path, target)
                self.assertEqual(checker.verify(self.report, 2), 1)

    def test_invalid_tls_certificate_cannot_pass_even_when_server_would_return_200(self):
        cert = Path(self.temp.name) / 'cert.pem'
        key = Path(self.temp.name) / 'key.pem'
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
                        '-keyout', str(key), '-out', str(cert), '-days', '1',
                        '-subj', '/CN=localhost'], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        server.socket = context.wrap_socket(server.socket, server_side=True)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            self.write_report(f'https://127.0.0.1:{server.server_port}/ok')
            self.assertEqual(checker.verify(self.report, 2), 1)
            self.assertEqual(Handler.requests, [])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main()
