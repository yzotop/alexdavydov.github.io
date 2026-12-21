"""Check the public walkthrough against the Office dataset with Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check(browser, origin, width):
    page = browser.new_page(viewport={"width": width, "height": 900}, has_touch=width == 390)
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(origin + "/") else r.abort())
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    source = (ROOT / "office/index.html").read_text().split("const catalogData = ", 1)[1]
    catalog, _ = json.JSONDecoder().raw_decode(source)
    rows = catalog["DATA-001"]["rows"]
    assert [row[0] for row in rows] == ["№16", "№17"]

    for entry in ["/", "/projects/"]:
        page.goto(origin + entry)
        page.locator("#open-office").click()
        page.wait_for_url(origin + "/projects/office/")

    for version in [0, 1]:
        amounts = [row[version + 1] for row in rows]
        assert page.locator(".state:visible dd").all_text_contents() == amounts
        winner = max(range(2), key=lambda i: int(amounts[i].replace(" ", "").replace(",", "")))
        assert winner == version, "The underlying example changed. Recheck the commentary."
        for index, button in enumerate(page.locator("[data-store]").all()):
            if width == 390:
                button.tap()
            else:
                button.press("Enter")
            expected = "Рекомендация подтверждается" if index == winner else "Рекомендация не проходит"
            if index == 2:
                expected = "Недостаточно данных"
            assert page.locator("[data-verdict]").inner_text() == expected
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("[data-store]").count() == 3
        page.locator('[data-store="16"]').click()
        page.locator("[data-swap]").click()
        assert page.locator('[data-store="16"]').get_attribute("aria-pressed") == "true"
        assert page.locator("[data-step]").nth(1 - version).get_attribute("aria-pressed") == "true"
    assert not errors, errors
    page.close()
    print(f"{width}px: Office data, both entry points and six recommendations passed")


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        try:
            for width in (390, 1440):
                check(browser, f"http://127.0.0.1:{server.server_port}", width)
        finally:
            browser.close()
            server.shutdown()
