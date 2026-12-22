"""Check the shared frame across menu sections and Workshop entry pages."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = "/materials/"
WORKSHOP = "/ai-first/workshop/"
WORKSHOP_ENTRIES = (
    "practicum/",
    "sasha/",
    "inventory/",
    "tournament/",
    "inventory/comparison/",
    "projects/cookie-cats/",
    "projects/upworthy/",
    "projects/ab-atlas/",
    "projects/cookie-cats/memos.html",
    "recipes/",
    "book/",
)
MEASURE = """heading => {
    const frame = heading.closest(".section-frame");
    if (!frame) throw Error("H1 is outside .section-frame");
    const box = frame.getBoundingClientRect();
    const css = getComputedStyle(frame);
    const h1 = heading.getBoundingClientRect();
    return {
        frameWidth: box.width,
        left: box.left + parseFloat(css.paddingLeft),
        right: box.right - parseFloat(css.paddingRight),
        headingLeft: h1.left,
        headingTop: h1.top,
        fontSize: getComputedStyle(heading).fontSize,
        fontFamily: getComputedStyle(heading).fontFamily,
        overflow: document.documentElement.scrollWidth - innerWidth
    };
}"""


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def check_office_desk(page, width):
    """The accepted Office app has its own frame, navigation and inline Manrope."""
    page.locator('.welcome-start').wait_for(state='visible')
    assert page.locator('.welcome-person').count() == 5
    assert page.locator('.welcome-route').count() == 3
    page.locator('#briefing-tab').click()
    page.locator('#briefing h1').wait_for(state='visible')
    page.evaluate('document.fonts.ready')
    heading = page.locator('#briefing h1')
    assert heading.inner_text() == 'Планёрка директора'
    assert page.locator('#briefing .tour-open').is_visible()
    assert page.locator('#briefing .engineering-open').is_visible()
    metrics = heading.evaluate('''h => {
        const box = h.closest('main.wrap').getBoundingClientRect();
        return {left:box.left, right:box.right, width:box.width,
            headingLeft:h.getBoundingClientRect().left,
            headingTop:h.getBoundingClientRect().top,
            fontSize:parseFloat(getComputedStyle(h).fontSize),
            fontFamily:getComputedStyle(h).fontFamily,
            overflow:document.documentElement.scrollWidth-innerWidth};
    }''')
    assert metrics['overflow'] == 0, (width,metrics)
    assert 10 <= metrics['left'] <= width/3, (width,metrics)
    assert metrics['right'] <= width-10 and metrics['width'] <= 1153, (width,metrics)
    assert abs(metrics['headingLeft']-metrics['left']) < 1, (width,metrics)
    assert 50 <= metrics['headingTop'] <= 280, (width,metrics)
    assert 26 <= metrics['fontSize'] <= 48 and 'Manrope' in metrics['fontFamily'], (width,metrics)
    assert page.locator('.bar nav button').count() == 9
    assert page.locator('.wordmark').is_visible()
    assert page.locator('.desk-site-links a[href="/"]').is_visible()
    assert page.locator('.desk-site-links a[href="/office/overview/#cases"]').count() == 1

    # Follow public deep links without reloading the Office document.
    for fragment, selector in [('tour', '.tour-forward'), ('engineering', '.build-grid'),
                               ('investigate', '.inv-vote'), ('rounds', '.round-grid'),
                               ('welcome', '.welcome-start'),
                               ('workday-example', '.day-play'), ('briefing', '#briefing h1')]:
        page.evaluate('value => { location.hash = value }', fragment)
        page.locator(selector).first.wait_for(state='visible', timeout=5000)


def check_pages(browser, origin, width):
    page = browser.new_page(viewport={"width": width, "height": 900})
    page.route("**/*", lambda route: route.continue_()
               if route.request.url.startswith(origin + "/") else route.abort())
    page.goto(origin + REFERENCE)
    paths = page.locator(".nav-links a").evaluate_all(
        "links => links.filter(a => a.origin === location.origin).map(a => a.pathname)"
    )
    expected = ["/projects/", "/research/", "/about/", "/companies/"]
    assert paths == expected, (width, paths)
    assert page.locator('#nav-drawer a[href="/materials/"][aria-current="page"]').count() == 1
    for path in ["/", *expected, WORKSHOP, "/workspace/articles/question-paths/"]:
        assert page.goto(origin + path).ok
        for selector in (".nav-links", ".nav-drawer-section--primary"):
            links = page.locator(selector + " a").evaluate_all("links => links.map(a => a.pathname)")
            assert links == expected, (path, width, links)
        assert page.locator('#nav-drawer a[href="/materials/"]').count() == 1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (path, width)
    # Retain the existing frame checks, including pages outside the primary menu.
    paths = [REFERENCE, "/office/", WORKSHOP, "/about/"]

    def measure(path):
        response = page.goto(origin + path)
        assert response.ok, (path, response.status)
        page.evaluate("document.fonts.ready")
        metrics = page.locator("main h1").evaluate(MEASURE)
        assert metrics["overflow"] == 0, (width, path, metrics)
        return metrics

    reference = measure(REFERENCE)
    for path in paths:
        if path == REFERENCE:
            continue
        if path == '/office/':
            response = page.goto(origin + path)
            assert response.ok, (path,response.status)
            check_office_desk(page,width)
            continue
        metrics = measure(path)
        assert metrics == reference, (width, path, metrics, "expected", reference)

    # Breadcrumbs may push the H1 down. The frame and heading scale stay shared.
    reference.pop("headingTop")
    for suffix in WORKSHOP_ENTRIES:
        path = WORKSHOP + suffix
        metrics = measure(path)
        metrics.pop("headingTop")
        assert metrics == reference, (width, path, metrics, "expected", reference)

    page.close()
    print(f"{width}px: {len(paths)} menu sections (including the standalone Office) and {len(WORKSHOP_ENTRIES)} Workshop entries PASS; reference {REFERENCE} {reference}")


if __name__ == "__main__":
    handler = partial(QuietHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch()
        try:
            for width in (320, 375, 901, 1280, 1440):
                check_pages(browser, f"http://127.0.0.1:{server.server_port}", width)
            from test_tournament_history import check_history
            check_history(browser, f"http://127.0.0.1:{server.server_port}")
        finally:
            browser.close()
            server.shutdown()
