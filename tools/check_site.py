"""Check that the paper comparisons remain complete at phone and desktop widths."""

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def check_layout(page):
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
        page.viewport_size
    )
    assert page.locator(".columns blockquote:visible").count() == 2
    # Corresponding parts of the two examples must share a baseline.
    starts = page.locator(".columns blockquote").evaluate_all(
        """quotes => quotes.map(q => Array.from(q.children, m => m.getBoundingClientRect().top))"""
    )
    assert all(len(row) == 4 for row in starts)
    assert all(abs(a - b) < 1 for a, b in zip(*starts, strict=True)), starts
    assert page.locator(".structure mark:visible").all_text_contents() == [
        "Divider",
        "short paragraph",
        "two longer paragraphs",
    ]
    colors = (
        page.locator(".columns blockquote")
        .first.locator("mark")
        .evaluate_all("marks => marks.map(m => getComputedStyle(m).backgroundImage)")
    )
    assert len(set(colors)) == 3 and colors[2] == colors[3]


def check_viewer(page, link):
    link.click()
    page.wait_for_function("""() => {
        const img = document.querySelector("dialog[open] img");
        return img && img.naturalWidth && img.style.visibility !== "hidden";
    }""")
    pane = page.locator(".pan")
    assert pane.evaluate(
        "el => el.scrollHeight <= el.clientHeight+1 && el.scrollWidth <= el.clientWidth+1"
    )
    width = pane.locator("img").bounding_box()["width"]
    page.get_by_role("button", name="Zoom in").click()
    assert pane.locator("img").bounding_box()["width"] > width
    page.get_by_role("button", name="Zoom out").click()
    page.keyboard.press("Escape")
    assert not page.locator("dialog").is_visible()


def check_components(page, base):
    page.goto(base)
    check_layout(page)
    cards = page.locator(".example")
    assert cards.count() == 3
    for card, count, ratio in zip(
        cards.all(), [3, 3, 2], ["1,128×", "42.96×", "142.38×"], strict=True
    ):
        assert card.locator("blockquote:visible").count() == count
        assert card.locator("strong").inner_text() == ratio
    assert page.locator(".example.lexical mark").all_text_contents() == ["—"] * 4
    for i, count in enumerate([1, 3]):
        page.locator(".reader button").nth(i).click()
        assert page.locator(".passages blockquote:visible").count() == count
        assert page.locator(".judgement:visible").count() == 1
    assert page.locator(".process li p:visible").count() == 5
    assert page.locator(".process img:visible").count() == 5
    page.locator(".process img").evaluate_all(
        "images => Promise.all(images.map(im => im.decode()))"
    )
    for link in page.locator(".process a").all():
        check_viewer(page, link)

    assert page.locator(".chart:visible").count() == 9
    assert page.locator(".chart + .overview").count() == 9
    for link in page.locator(".chart + .overview").all():
        check_viewer(page, link)
    for button in page.locator("#families .switch button").all():
        button.click()
        page.locator("#families img").evaluate("img => img.decode()")
        assert page.locator(".mean-row:visible").count() == 4
    assert page.locator("#similarity option").count() == 12
    for i in range(12):
        page.locator("#similarity select").select_option(index=i)
        assert page.locator(".scores b:visible").count() == 18
    for button, count in zip(
        page.locator("#benchmarks button").all(), [16, 16, 11, 9, 10], strict=True
    ):
        button.click()
        assert page.locator("#benchmarks circle").count() == count
    assert page.locator(".swarm-row i:not(.diamond)").count() == 204
    for chart, size in zip(
        page.locator("#domains, .pairs .chart").all(), [10, 7, 3, 9], strict=True
    ):
        for button in chart.locator(".switch button").all():
            button.click()
            n = 3 if button.inner_text() == "All levels" else 1
            assert chart.locator(".measure:visible").count() == n * size
            if n == 3 and page.viewport_size["width"] >= 961:
                rows = chart.locator(".pair-column").evaluate_all(
                    "cols => cols.map(c => Array.from(c.querySelectorAll('.measure'), el => el.getBoundingClientRect().top))"
                )
                assert all(
                    max(row) - min(row) < 1 for row in zip(*rows, strict=True)
                ), rows
    for level in page.locator("#counts button").all():
        level.click()
        assert page.locator(".count-row:visible").count() == 6
    for level in page.locator("#distances .toolbar button").all():
        level.click()
        for method in page.locator("#distances .phase button").all():
            method.click()
            assert page.locator("#distances tbody td:visible").count() == 8
            assert page.locator("#distances svg rect").count() == 4
    page.locator('nav a[href="blog.html"]').click()
    page.wait_for_url("**/blog.html")
    check_layout(page)
    assert [
        a.locator("blockquote:visible").count() for a in page.locator(".story").all()
    ] == [6, 6, 3, 2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url", default=(Path(__file__).resolve().parents[1] / "index.html").as_uri()
    )
    args = parser.parse_args()
    with sync_playwright() as pw:
        for engine in (pw.chromium, pw.firefox):
            browser = engine.launch()
            for width in (1360, 390):
                page = browser.new_page(
                    viewport={"width": width, "height": 850}, reduced_motion="reduce"
                )
                page.set_default_timeout(8000)
                errors = []
                page.on("pageerror", errors.append)
                check_components(page, args.url)
                if width == 1360:
                    page.goto(args.url)
                    for tablet_width in (511, 768, 940, 1024):
                        page.set_viewport_size({"width": tablet_width, "height": 850})
                        check_layout(page)
                        assert page.locator(".process li").evaluate_all(
                            """steps => steps.every(step =>
                            step.querySelector("p").getBoundingClientRect().left >=
                            step.querySelector("img").getBoundingClientRect().right)"""
                        )
                assert not errors, errors
                page.close()
                print(f"{engine.name} at {width}px passed")
            browser.close()


if __name__ == "__main__":
    main()
