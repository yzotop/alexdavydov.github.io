"""One local server/browser; affected routes plus existing full contracts on fallback."""
from functools import partial
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
import argparse,json,os
from playwright.sync_api import sync_playwright
from check_release_demos import DemoServer,Quiet
ROOT=Path(__file__).resolve().parents[1]

def check_page(browser,origin,path,width):
    context=browser.new_context(viewport={'width':width,'height':844 if width==390 else 900},is_mobile=width==390,has_touch=width==390)
    errors=[]
    def intercept(r):
        if r.request.url.startswith(origin+'/'):r.continue_()
        else:
            # Analytics is explicitly optional. Unknown critical dependencies cannot silently pass offline.
            if r.request.resource_type in {'script','stylesheet','font','image','fetch','xhr'} and r.request.url not in {'https://gc.zgo.at/count.js','http://gc.zgo.at/count.js'}:
                errors.append('external runtime dependency: '+r.request.url)
            r.abort()
    context.route('**/*',intercept)
    page=context.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('response',lambda r:errors.append(f'HTTP {r.status} {r.url}') if r.url.startswith(origin+'/') and r.status>=400 else None)
    page.on('requestfailed',lambda r:errors.append(f'failed {r.url}: {r.failure}') if r.url.startswith(origin+'/') and r.failure!='net::ERR_ABORTED' else None)
    try:
        response=page.goto(origin+path,wait_until='networkidle');assert response and response.ok,(path,response.status if response else None)
        page.evaluate('document.fonts.ready')
        assert page.locator('main, article, [role=main]').count(),(path,'no main')
        assert page.locator('h1').count() or page.locator('.welcome-start').count(),(path,'no heading/Office welcome')
        assert page.evaluate('Math.max(document.documentElement.scrollWidth,document.documentElement.clientWidth)') <= width,(path,width,'horizontal overflow or missing viewport')
        assert not errors,(path,width,errors)
    finally:context.close()
    print(f'{width}px {path} resources, JS, heading, overflow PASS')

def run(root,plan):
    with DemoServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as server,sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start();origin=f'http://127.0.0.1:{server.server_port}'
        launch={'channel':os.environ['DAVY_BROWSER_CHANNEL']} if os.environ.get('DAVY_BROWSER_CHANNEL') else {}
        browser=pw.chromium.launch(**launch)
        try:
            for width in plan['widths']:
                for path in plan['routes']:check_page(browser,origin,path,width)
            if plan['full']:
                from check_section_layout import check_pages
                from test_tournament_history import check_history
                from check_release_demos import check as demos
                from test_office_walkthrough import check as office
                for width in (320,375,901,1280,1440):check_pages(browser,origin,width)
                check_history(browser,origin)
                for width in (390,1440):demos(browser,origin,width);office(browser,origin,width)
        finally:browser.close();server.shutdown()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-json',required=True);a=p.parse_args()
    run(ROOT,json.loads(a.plan_json))
