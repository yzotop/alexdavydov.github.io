"""Exercise the real memo page in an isolated browser, with no external requests."""
import shutil
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ATLAS = Path(__file__).resolve().parents[1] / "ai-first/workshop/projects/ab-atlas"
URL = "http://atlas.test/decision/"
A, B = "NA-2715", "OES-veterans-benefits"


def local_files(route):
    url = urlsplit(route.request.url)
    path = ATLAS / url.path.lstrip("/")
    if path.is_dir():
        path /= "index.html"
    if url.hostname == "atlas.test" and path.is_file() and path.resolve().is_relative_to(ATLAS):
        route.fulfill(path=path)
    else:
        route.abort()


def check(browser, blocked=False):
    page = browser.new_page()
    page.route("**/*", local_files)
    page.set_default_timeout(5000)
    if blocked:
        page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw Error()}})")
    page.goto(URL + "?case=" + A)
    page.wait_for_selector("#memo-source a")
    page.fill("#basis", "Only for A")
    if not blocked:
        page.goto(URL + "?case=" + B)
        page.wait_for_selector("#memo-source a")
    else:
        page.select_option("#memo-case", B)
    assert page.input_value("#memo-case") == B
    assert "Only for A" not in page.input_value("#preview")
    page.fill("#basis", "Only for B")
    page.select_option("#memo-case", A)
    assert page.input_value("#basis") == "Only for A"
    page.select_option("#memo-case", B)
    assert page.input_value("#basis") == "Only for B"
    page.locator("#cards button", has_text="В записку").first.click()
    assert page.input_value("#basis") == ""
    page.select_option("#memo-case", A)
    assert page.input_value("#basis") == "Only for A"
    if not blocked:
        page.reload()
        page.wait_for_selector("#memo-source a")
        assert page.input_value("#basis") == "Only for A"
    page.close()


def check_unassigned(browser):
    page = browser.new_page()
    page.route("**/*", local_files)
    page.goto(URL)
    page.wait_for_selector("#memo-case option[value='NA-2715']", state="attached")
    page.fill("#basis", "Before first citation")
    page.select_option("#memo-case", A)
    assert page.input_value("#basis") == "Before first citation"
    page.select_option("#memo-case", "")
    page.select_option("#memo-case", B)
    assert page.input_value("#basis") == ""
    page.close()


def check_legacy(browser):
    page = browser.new_page()
    page.route("**/*", local_files)
    page.add_init_script("""localStorage.setItem('davydov-atlas-decision-v1',
        JSON.stringify({source:'NA-2715', basis:'Legacy draft'}))""")
    page.goto(URL + "?case=" + B)
    page.wait_for_selector("#memo-source a")
    assert page.input_value("#basis") == ""
    page.select_option("#memo-case", A)
    assert page.input_value("#basis") == "Legacy draft"
    page.close()


if __name__ == "__main__":
    with sync_playwright() as runner:
        browser = runner.chromium.launch(executable_path=shutil.which("chromium"))
        check(browser)
        check(browser, blocked=True)
        check_legacy(browser)
        check_unassigned(browser)
        browser.close()
    print("Atlas memo isolation, storage fallback and legacy draft passed")
