"""Regressions for scope, offline integrity, resource failures and external diagnostics."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from functools import partial
import json,os,unittest
from site_change_plan import plan,changes,snapshot
from site_link_policy import internal_errors
from check_site_policy import check_url,decide_external,syntax_errors

class FastReliable(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        (self.root/'_config.yml').write_text('exclude:\n  - scripts\n  - docs\n')
        (self.root/'index.html').write_text('<main><h1>Home</h1><a href="/archive/">Archive</a></main>')
        (self.root/'archive').mkdir();(self.root/'archive/index.html').write_text('<main><h1>Archive</h1><script src="/shared.js"></script></main>')
        (self.root/'shared.js').write_text('')
    def test_archive_bad_anchor_cannot_be_ignored(self):
        (self.root/'archive/index.html').write_text('<a href="/#missing">Old</a>')
        self.assertEqual(internal_errors(self.root,{'dynamic_anchors':{}})[0][0]['error'],'missing_anchor')
    def test_article_selects_article_and_entry(self):
        selected=plan(self.root,['archive/index.html'])
        self.assertFalse(selected['full']);self.assertEqual(selected['routes'],['/','/archive/'])
    def test_asset_reverse_dependency(self):
        self.assertEqual(plan(self.root,['shared.js'])['routes'],['/','/archive/'])
    def test_global_component_and_unknown_fall_back_to_full(self):
        for name in ['style.css','_partials/site-header.html','scripts/generate_sitemap.py','mystery.bin','removed.html']:
            self.assertTrue(plan(self.root,[name])['full'],name)
    def test_manifest_detects_changes_including_checker_tampering(self):
        with TemporaryDirectory() as output:
            baseline=Path(output)/'snapshot.json';baseline.write_text(json.dumps(snapshot(self.root)))
            (self.root/'shared.js').write_text('changed')
            self.assertEqual(changes(self.root,baseline),['shared.js'])
            (self.root/'scripts').mkdir();(self.root/'scripts/test.py').write_text('pass')
            self.assertTrue(plan(self.root,changes(self.root,baseline))['full'])
    def test_url_syntax_mandatory_without_network(self):
        self.assertEqual(len(syntax_errors([('index.html','https://example.com:bad/a')])),1)
        self.assertEqual(len(syntax_errors([('index.html','https://example.com/a b')])),1)
        self.assertEqual(syntax_errors([('index.html','https://example.com/a?q=1')]),[])
    def test_actual_http_429_999_and_repeated404(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):self.send_response(int(self.path[1:]));self.end_headers()
            def log_message(self,*a):pass
        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                for code in (429,999,404,410):
                    url=f'http://127.0.0.1:{server.server_port}/{code}'
                    row=check_url(url,timeout=1,delays=(0,))
                    defects,observed=decide_external([{'source':'index.html','url':url}],[],[row])
                    self.assertEqual(row['status'],'confirmed_broken' if code in {404,410} else 'unverified')
                    self.assertEqual(bool(defects),code in {404,410});self.assertFalse(observed[0]['release_blocking'])
            finally:server.shutdown()
    def test_new_untracked_page_is_not_missed_by_counter_check(self):
        import subprocess
        from check_goatcounter import published
        subprocess.run(['git','init','--quiet'],cwd=self.root,check=True)
        subprocess.run(['git','add','index.html'],cwd=self.root,check=True)
        self.assertIn('archive/index.html',published(str(self.root)))
    def test_partial_transfer_is_not_success(self):
        from site_link_policy import classify
        self.assertEqual(classify([{'code':200,'transport_exit':18}]),'unverified')
    def test_generated_asset_is_exact_and_cannot_override_checked_source(self):
        from check_delivery import include_generated,verify,digest
        path='assets/css/style.css';data=b'body{color:black}';sha=digest(data)
        expected=include_generated({}, {path:sha})
        with TemporaryDirectory() as output:
            built=Path(output);(built/'assets/css').mkdir(parents=True);(built/path).write_bytes(data)
            verify(built,expected)
            (built/path).write_bytes(b'changed')
            with self.assertRaises(ValueError):verify(built,expected)
        with self.assertRaises(ValueError):include_generated({path:'0'*64},{path:sha})
        with self.assertRaises(ValueError):include_generated({}, {'../escape.css':sha})
    def test_artifact_drift_and_postdeploy_body_mismatch_fail(self):
        from check_delivery import manifest,verify,live
        from check_release_demos import DemoServer,Quiet
        expected=manifest(self.root);verify(self.root,expected)
        (self.root/'index.html').write_text('drift')
        with self.assertRaises(ValueError):verify(self.root,expected)
        with DemoServer(('127.0.0.1',0),partial(Quiet,directory=str(self.root))) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                with self.assertRaisesRegex(ValueError,'unverified'):
                    live(f'http://127.0.0.1:{server.server_port}',expected,['index.html'],deadline=.05)
                live(f'http://127.0.0.1:{server.server_port}',manifest(self.root),['index.html'],deadline=1)
            finally:server.shutdown()
    def test_common_component_overflow_actually_fails_in_browser(self):
        from playwright.sync_api import sync_playwright
        from check_release_demos import DemoServer,Quiet
        from check_changed_pages import check_page
        (self.root/'shared.css').write_text('html{min-width:2000px!important}')
        (self.root/'index.html').write_text('<link rel="stylesheet" href="/shared.css"><main><h1>Home</h1></main>')
        with DemoServer(('127.0.0.1',0),partial(Quiet,directory=str(self.root))) as server,sync_playwright() as pw:
            Thread(target=server.serve_forever,daemon=True).start()
            browser=pw.chromium.launch(**({'channel':os.environ['DAVY_BROWSER_CHANNEL']} if os.environ.get('DAVY_BROWSER_CHANNEL') else {}))
            try:
                with self.assertRaisesRegex(AssertionError,'horizontal overflow'):check_page(browser,f'http://127.0.0.1:{server.server_port}','/',390)
                (self.root/'shared.css').unlink()
                with self.assertRaises(AssertionError):check_page(browser,f'http://127.0.0.1:{server.server_port}','/',1440)
            finally:browser.close();server.shutdown()

if __name__=='__main__':unittest.main(verbosity=2)
