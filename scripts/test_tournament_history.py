#!/usr/bin/env python3
"""Browser regression: restore reader disclosures in their own history entry."""
from pathlib import Path
from playwright.sync_api import expect

PATH = "/ai-first/workshop/tournament/"


def check_history(browser, origin, widths=(375, 390, 1280), screenshots=None):
    for width in widths:
        context = browser.new_context(viewport={"width": width, "height": 844},
                                      is_mobile=width < 600, has_touch=width < 600)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route("**/*", lambda route: route.continue_()
                   if route.request.url.startswith(origin + "/") else route.abort())

        def settle():
            page.wait_for_timeout(220)

        def at_reading_position(element):
            expect(element).to_be_visible()
            box = element.bounding_box()
            bottom = page.locator(".nav").bounding_box()["height"] + page.locator("#reader-toc").bounding_box()["height"]
            assert bottom + 4 <= box["y"] < 844, (width, box, bottom)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

        cases = [
            ("season", "rounds", "first-season", "raw/stocks-T4-review-answer.json"),
            ("repeat", "repeat-T4", "stocks-repeat", "repeat/raw/stocks-clarified-T4-review-answer.json"),
            ("pair", "pair-case-42", "review-pair", "review-pair/raw/case-42-review-answer.json"),
            ("gate", "gate-case-309", "approval-gate", "approval-gate/after/raw/case-309-review-answer.json"),
        ]
        for label, anchor, chapter, raw in cases:
            page.goto(origin + PATH + "#" + anchor, wait_until="networkidle")
            settle()
            if label == "season":
                page.locator("#spectate").click()
                page.locator('[data-round="stocks"]').click()
                page.locator("#main-team").select_option("T4")
                step = page.locator("#matches .trn-step").filter(has=page.locator("b", has_text="Отдельное ревью"))
                disclosure = step.locator("details")
                download = step.locator(":scope > a")
            else:
                download = page.locator(f'a[href="{raw}"]').first
                disclosure = download.locator("xpath=ancestor::details[1]")
            disclosure.locator(":scope > summary").click()
            expect(disclosure).to_have_attribute("open", "")
            text = disclosure.inner_text()
            download.scroll_into_view_if_needed()
            settle()
            before_y = page.evaluate("scrollY")
            download.click()
            page.wait_for_url("**/" + raw)
            assert page.locator("body").inner_text().strip().startswith("{")
            page.go_back(wait_until="networkidle")
            settle()
            expect(disclosure).to_have_attribute("open", "")
            assert disclosure.inner_text() == text
            assert abs(page.evaluate("scrollY") - before_y) <= 2, (width, label, "reading position changed")
            box = disclosure.bounding_box()
            assert box["y"] < 844 and box["y"] + box["height"] > 150, (width, label, box)
            if label == "season":
                expect(page.locator("#main-team")).to_have_value("T4")
                expect(page.locator('[data-round="stocks"]')).to_have_attribute("aria-pressed", "true")
            if screenshots:
                page.screenshot(path=str(Path(screenshots) / f"{width}-{label}-after-back.png"))
            # An explicit close survives reloading the same entry, even with its old deep hash.
            disclosure.locator(":scope > summary").click()
            settle()
            page.reload(wait_until="networkidle")
            settle()
            assert not disclosure.evaluate("element => element.open"), (width, label, "explicit close lost")
            # The page's return link still closes its protocol and lands below the sticky navigation.
            page.locator(f'#{chapter} > details[data-trn-protocol] a[data-reader-close]').first.click()
            settle()
            assert not page.locator(f'#{chapter} > details[data-trn-protocol]').first.evaluate("e => e.open")
            at_reading_position(page.locator("#" + chapter))
            print(f"{width}px {label}: JSON/Back restores answer and position; explicit close and chapter return PASS", flush=True)

        # Separate same-document history entries preserve their own closed/open sets.
        page.goto(origin + PATH + "#pair-case-42", wait_until="networkidle")
        review = page.locator('#pair-case-42 [data-kind="review"] details')
        review.locator("summary").click()
        page.locator('.trn-reader-toc a[href="#stocks-repeat"]').click()
        page.locator("#pair-protocol-details > summary").click()
        settle()
        page.locator('.trn-reader-toc a[href="#approval-gate"]').click()
        settle()
        page.go_back()
        settle()
        assert not page.locator("#pair-protocol-details").evaluate("e => e.open")
        page.go_back()
        settle()
        expect(review).to_have_attribute("open", "")
        # A new tab has no snapshot, including another visit to the same deep URL.
        fresh = context.new_page()
        fresh.goto(origin + PATH + "#pair-case-42", wait_until="networkidle")
        assert not fresh.locator('#pair-case-42 [data-kind="review"] details').evaluate("e => e.open")
        fresh.close()
        assert not errors, errors
        context.close()
        print(f"{width}px: per-entry history, fresh visit and JavaScript errors PASS", flush=True)


if __name__ == "__main__":
    import argparse
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin")
    parser.add_argument("--screenshots")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            check_history(browser, args.origin.rstrip("/"), screenshots=args.screenshots)
        finally:
            browser.close()
