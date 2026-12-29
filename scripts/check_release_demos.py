"""Smoke-test public demo interactions locally without models or external requests."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import os
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def copyfile(self,*args):
        try: super().copyfile(*args)
        except (BrokenPipeError,ConnectionResetError): pass

def check(browser,origin,width):
    context=browser.new_context(viewport={'width':width,'height':844 if width==390 else 900},has_touch=width==390,is_mobile=width==390)
    context.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') else r.abort())
    page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(origin+'/projects/trusted-metrics/#demo')
    page.locator('[data-step="1"]').click();expect(page.locator('.state').nth(1)).to_be_visible()
    page.locator('[data-step="0"]').click();expect(page.locator('.state').nth(0)).to_be_visible()
    page.goto(origin+'/engineering/trusted-metrics/#receipt');page.locator('[data-version="edited"]').click();expect(page.locator('#status')).to_have_text('REFUSED')
    page.locator('[data-version="original"]').click();expect(page.locator('#status')).to_have_text('ADMITTED')
    page.goto(origin+'/engineering/metric-knowledge/')
    page.locator('#examples button').first.wait_for()
    for i in range(page.locator('#examples button').count()):
        page.locator('#examples button').nth(i).click()
    for i in range(page.locator('#modes button').count()):
        page.locator('#modes button').nth(i).click()
    page.goto(origin+'/engineering/sourcewatch/')
    for selector in ['#swapped','#original','#reordered','#ordered','#late','#none','#both']:
        page.locator(selector).click()
    page.goto(origin+'/engineering/experiment-reviewer/')
    for value in page.locator('#scenario option').evaluate_all('(all)=>all.map(o=>o.value)'):
        page.locator('#scenario').select_option(value)
        assert page.locator('#verdict').inner_text().strip()
    page.goto(origin+'/office/year/#guard-demo');expect(page.locator('#guard-demo')).to_be_visible();page.locator('#guard-demo a').click();expect(page).to_have_url(origin+'/office/sas02-demo/')
    link=page.locator('#sas02-open-receipt');expect(link).to_be_hidden();expect(page.locator('#sas02-demo-receipt')).to_be_hidden()
    page.locator('#sas02-average').fill('342,28');page.locator('[name=leading][value=within]').check();page.locator('[name=conclusion][value=descriptive]').check();page.locator('#sas02-submit').click();expect(link).to_be_hidden()
    page.locator('#sas02-average').fill('341,94');page.locator('#sas02-submit').click();expect(link).to_be_visible();link.click();expect(page.locator('#sas02-receipt-content')).to_be_visible()
    page.go_back();expect(page.locator('#sas02-average')).to_have_value('341,94')
    page.locator('#sas02-average').fill('342,28');expect(link).to_be_hidden()
    page.goto(origin+'/cases/black-tea/');page.locator('article details').evaluate_all('(all)=>all.forEach(d=>d.open=true)')
    assert page.locator('article a[href^="http"],article a[href^="//"],article [onclick],article button:empty').count()==0
    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
    # Exact dynamic hashes are validated against dataset IDs, not ignored by prefix.
    with page.expect_response(lambda r:'/ai-first/workshop/projects/ab-atlas/cases.json' in r.url,timeout=30000) as loaded:
        page.goto(origin+'/ai-first/workshop/projects/ab-atlas/#A-0bad33')
    assert loaded.value.status==200
    expect(page.locator('[id="A-0bad33"]')).to_be_visible(timeout=30000)
    page.goto(origin+'/ai-first/workshop/#colleague');page.wait_for_url(origin+'/ai-first/workshop/practicum/july/')
    page.goto(origin+'/office/#investigate');expect(page.locator('.inv-vote').first).to_be_visible(timeout=10000)
    assert not errors,errors
    context.close();print(f'{width}px: Copilot, SAS02 refusal/receipt/retention, tea, archive/Office hash routes PASS')

class DemoServer(ThreadingHTTPServer):
    request_queue_size=64

if __name__=='__main__':
    with DemoServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT))) as server,sync_playwright() as p:
        Thread(target=server.serve_forever,daemon=True).start()
        launch={'channel':os.environ['DAVY_BROWSER_CHANNEL']} if os.environ.get('DAVY_BROWSER_CHANNEL') else {}
        browser=p.chromium.launch(**launch)
        try:
            for width in [390,1440]:check(browser,f'http://127.0.0.1:{server.server_port}',width)
        finally:browser.close();server.shutdown()
