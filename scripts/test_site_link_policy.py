"""Policy regressions: archive cannot bypass internal integrity or new links."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import time
import unittest
from check_site_policy import check_url,decide_external,probe_groups
from site_link_policy import internal_errors,external_scope,external_occurrences,classify,with_core_resources

class PolicyChecks(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        (self.root/'_config.yml').write_text('exclude:\n  - docs\n  - scripts\n')
        (self.root/'index.html').write_text('<h1 id="top">Home</h1><a href="/archive/">Archive</a>')
        (self.root/'archive').mkdir();(self.root/'archive/index.html').write_text('<h1 id="proof">Archive</h1>')
        self.config={'core_urls':['/'],'core_prefixes':['/projects/'],'dynamic_anchors':{}}
    def test_broken_internal_target_in_archive_blocks(self):
        (self.root/'archive/index.html').write_text('<a href="/gone/">Old internal</a>')
        self.assertEqual(internal_errors(self.root,self.config)[0][0]['error'],'missing_target')
    def test_broken_internal_anchor_in_archive_blocks(self):
        (self.root/'archive/index.html').write_text('<a href="/#missing">Old anchor</a>')
        self.assertEqual(internal_errors(self.root,self.config)[0][0]['error'],'missing_anchor')
    def test_existing_but_unpublished_target_blocks(self):
        (self.root/'docs').mkdir();(self.root/'docs/private.html').write_text('<h1>Source only</h1>')
        (self.root/'archive/index.html').write_text('<a href="/docs/private.html">Not published</a>')
        self.assertEqual(internal_errors(self.root,self.config)[0][0]['error'],'unpublished_target')
    def test_unresolved_redirect_response_is_not_verified(self):
        self.assertEqual(classify([{'code':301}]),'unverified')
    def test_external_image_and_shared_core_resource_are_required(self):
        (self.root/'archive/shared.css').write_text('body{background:url(https://image.example/a.png)}')
        (self.root/'index.html').write_text('<link rel="stylesheet" href="/archive/shared.css"><img src="https://image.example/b.png">')
        cfg=with_core_resources(self.root,self.config)
        self.assertIn('archive/shared.css',cfg['core_resource_files'])
        self.assertIn(('index.html','https://image.example/b.png'),external_occurrences(self.root))
        self.assertIn(('archive/shared.css','https://image.example/a.png'),external_occurrences(self.root))
        req,_=external_scope([('archive/shared.css','https://image.example/a.png')],cfg,{'occurrences':[{'source':'archive/shared.css','url':'https://image.example/a.png'}]})
        self.assertEqual(len(req),1)
    def test_host_429_defers_remaining_urls_without_hiding_them(self):
        calls=[]
        def limited(url):
            calls.append(url)
            return {'url':url,'status':'unverified','attempts':[{'code':429}]}
        rows=probe_groups(['https://rate.example/a','https://rate.example/b'],probe=limited)
        self.assertEqual(len(calls),1);self.assertEqual(len(rows),2)
        self.assertEqual(rows[1]['reason'],'deferred_after_host_429')
    def test_existing_anchor_passes(self):
        (self.root/'archive/index.html').write_text('<a href="/#top">Top</a>')
        self.assertEqual(internal_errors(self.root,self.config)[0],[])
    def test_redirect_cycle_blocks(self):
        (self.root/'archive/index.html').write_text('<meta http-equiv="refresh" content="0;url=/archive/">')
        self.assertEqual(internal_errors(self.root,self.config)[0][0]['error'],'redirect_cycle')
    def test_redirect_anchor_is_checked_at_destination(self):
        (self.root/'archive/index.html').write_text('<meta http-equiv="refresh" content="0;url=/#top">')
        self.assertEqual(internal_errors(self.root,self.config)[0],[])
    def test_old_archive_timeout_is_reported_not_release_blocking(self):
        row={'source':'archive/index.html','url':'https://old.example/source'}
        req,arc=external_scope([(row['source'],row['url'])],self.config,{'occurrences':[row]})
        blocking,report=decide_external(req,arc,[{'url':row['url'],'status':'unverified','attempts':[{'code':0}]}])
        self.assertEqual(blocking,[]);self.assertEqual(report[0]['status'],'unverified');self.assertFalse(report[0]['release_blocking'])
    def test_new_archive_url_remains_required(self):
        req,arc=external_scope([('archive/index.html','https://new.example/source')],self.config,{'occurrences':[]})
        self.assertEqual(len(req),1);self.assertEqual(arc,[])
    def test_new_occurrence_of_old_url_is_required(self):
        row={'source':'archive/index.html','url':'https://old.example/source'}
        req,arc=external_scope([('other/index.html',row['url'])],self.config,{'occurrences':[row]})
        self.assertEqual(len(req),1)
    def test_core_external_timeout_is_unverified_not_a_local_release_blocker(self):
        row={'source':'index.html','url':'https://old.example/source'}
        req,arc=external_scope([(row['source'],row['url'])],self.config,{'occurrences':[row]})
        self.assertEqual(decide_external(req,arc,[{'url':row['url'],'status':'unverified'}])[0],[])
    def test_url_used_by_core_is_not_downgraded_by_archive(self):
        rows=[('index.html','https://same.example'),('archive/index.html','https://same.example')]
        req,arc=external_scope(rows,self.config,{'occurrences':[{'source':s,'url':u} for s,u in rows]})
        self.assertEqual(len(req),2);self.assertEqual(arc,[])
    def test_two_404s_confirm_broken_but_timeout_does_not(self):
        self.assertEqual(classify([{'code':404},{'code':404}]),'confirmed_broken')
        self.assertEqual(classify([{'code':0},{'code':0}]),'unverified')
        self.assertEqual(classify([{'code':404},{'code':200}]),'ok')
    def test_real_timeout_of_old_archive_source_is_report_only(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                time.sleep(.1)
                try: self.send_response(200);self.end_headers()
                except (BrokenPipeError,ConnectionResetError): pass
            def log_message(self,*args): pass
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler);Thread(target=server.serve_forever,daemon=True).start()
        try:
            url=f'http://127.0.0.1:{server.server_port}/slow'
            observation=check_url(url,timeout=.01,delays=(0,))
            row={'source':'archive/index.html','url':url}
            req,arc=external_scope([('archive/index.html',url)],self.config,{'occurrences':[row]})
            blocking,report=decide_external(req,arc,[observation])
            self.assertEqual(blocking,[])
            self.assertEqual(report[0]['status'],'unverified')
            self.assertEqual(len(report[0]['attempts']),2)
        finally: server.shutdown();server.server_close()
    def test_actual_local_http_retries_confirm_404(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self): self.send_response(404);self.end_headers()
            def log_message(self,*args): pass
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler);Thread(target=server.serve_forever,daemon=True).start()
        try: self.assertEqual(check_url(f'http://127.0.0.1:{server.server_port}/',delays=(0,))['status'],'confirmed_broken')
        finally: server.shutdown();server.server_close()

if __name__=='__main__': unittest.main(verbosity=2)
