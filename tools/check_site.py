"""Exercise the paper homepage, interactive analysis and case studies in two browsers."""

import argparse
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

# Expected mark counts and a representative readout for each original panel.
PLOTS = {
    "families": (252, "AMW", "MMD", "Gemma 4 31B Thinking", "≈"),
    "similarity": (216, "Overall similarity", "Rank", "0.55", "1 of 72"),
    "benchmarks": (62, "Slop rank", "Benchmark rank", "Creative Writing"),
    "domains": (237, "AMW", "Student Essay", "1.121"),
    "evolution-a": (21, "AMW", "Qwen 3.5 2B", "Change", "+13.0%"),
    "evolution-b": (9, "AMW", "Claude Code", "Change", "-6.9%"),
    "evolution-c": (27, "AMW", "OLMo 3 7B Instruct", "Change", "+476.3%"),
    "deslopping": (42, "Newly selected", "GPT-5.6 Sol", "2,576"),
}


def center(item):
    item.evaluate("el => el.scrollIntoView({behavior:'instant',block:'center'})")


def check_width(page):
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
        page.viewport_size
    )


def check_edges(page, sections, full_width):
    """The reading pages and the homepage share the same left edge and chart width."""
    dimensions = page.locator("main").bounding_box()
    width = min(1560, page.viewport_size["width"] * 0.9)
    assert abs(dimensions["width"] - width) <= 1
    left = dimensions["x"]
    for item in page.locator("nav, footer, h1, " + sections).all():
        assert abs(item.bounding_box()["x"] - left) <= 1, item
    for item in page.locator(full_width).all():
        box = item.bounding_box()
        assert abs(box["x"] - left) < 1 and abs(box["width"] - width) < 1, item


def check_layout(page):
    check_width(page)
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


def check_viewer(page, link, marks=None):
    link.click()
    page.wait_for_function("""() => {
        const img = document.querySelector("dialog[open] img");
        return img && img.naturalWidth && img.style.visibility !== "hidden";
    }""")
    pane = page.locator(".pan")
    # Homepage figures open at a readable size for panning. The analysis
    # overviews open fitted to the dialog instead.
    if not marks:
        assert pane.evaluate(
            "el => el.scrollHeight <= el.clientHeight+1 && el.scrollWidth <= el.clientWidth+1"
        )
    width = pane.locator("img").bounding_box()["width"]
    page.get_by_role("button", name="Zoom in").click()
    assert pane.locator("img").bounding_box()["width"] > width
    if marks:
        check_overlay(pane, marks)
        page.get_by_role("button", name="Fit to window").click()
        assert pane.evaluate(
            "el => el.scrollWidth <= el.clientWidth+1 && el.scrollHeight <= el.clientHeight+1"
        )
        page.get_by_role("button", name="Zoom in").click()
    page.get_by_role("button", name="Zoom out").click()
    page.keyboard.press("Escape")
    assert not page.locator("dialog").is_visible()


def check_tip(page, locator, *expected):
    page.mouse.move(0, 0)
    center(locator)
    if page.viewport_size["width"] < 760:
        locator.tap()
    else:
        # Flush scroll events, which dismiss unpinned popovers.
        page.evaluate(
            "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"
        )
        locator.hover()
    tip = page.locator(".chart-tip")
    tip.wait_for(state="visible")
    content = tip.inner_text()
    assert all(piece in content for piece in expected), content
    assert tip.evaluate("""el => {
       const r = el.getBoundingClientRect();
       return r.x >= 0 && r.y >= 0 && r.right <= innerWidth && r.bottom <= innerHeight;
    }""")
    page.keyboard.press("Escape")
    assert tip.is_hidden()


def check_methods(page):
    assert page.locator(".process li p:visible").count() == 5
    assert page.locator(".walkthrough img:visible").count() == 5
    page.locator(".walkthrough img").evaluate_all(
        "images => Promise.all(images.map(im => im.decode()))"
    )
    if page.locator(".player").is_visible():
        for i, button in enumerate(page.locator(".process h3 button").all()):
            button.click()
            assert page.locator(".player h3").inner_text() == button.inner_text()
            assert page.locator(".canvas svg use").count() > 15
            assert (
                page.locator(".filmstrip button").nth(i).get_attribute("aria-pressed")
                == "true"
            )
            check_viewer(page, page.locator(".canvas"))
    else:
        for link in page.locator(".process a").all():
            check_viewer(page, link)


def check_tree(page):
    for i, button in enumerate(page.locator("#families .switch button").all()):
        button.click()
        page.locator("#families img").evaluate("img => img.decode()")
        assert page.locator(".mean-row:visible").count() == 4
        assert page.locator("#families .leaf[data-tip]").count() == 63
        assert page.locator("#families .branches path").count() == 183
        assert page.locator("#model-id option").count() == 63
        page.locator("#model-id").select_option("9")
        assert page.locator("#families .picked").get_attribute("data-id") == "9"
        assert "≈" in page.locator(".model-readout").inner_text()
        if page.viewport_size["width"] >= 760:
            check_tip(
                page,
                page.locator('#families .leaf[data-id="9"] .label-hit'),
                "Claude Opus 5",
                "AMW",
                "MMD",
                "≈",
            )
    page.locator(".enlarge").click()
    page.wait_for_function(
        "document.querySelector('dialog img').style.visibility !== 'hidden'"
    )
    assert page.locator("dialog .leaf").count() == 63
    check_tip(
        page,
        page.locator('dialog .leaf[data-id="61"] .label-hit'),
        "Claude Opus 5.5",
        "Mean normalized ranks",
    )
    page.get_by_role("button", name="Close").click()


def check_motion(page):
    page.emulate_media(reduced_motion="no-preference")

    if page.viewport_size["width"] >= 861:
        center(page.locator(".player"))
        page.locator(".restart").click()
        page.wait_for_function(
            "document.querySelector('.player progress').value > 0.05"
        )
        page.locator(".run").click()
        value = page.locator("progress").evaluate("p => p.value")
        page.wait_for_timeout(150)
        assert page.locator("progress").evaluate("p => p.value") == value
        page.locator(".run").click()
        page.wait_for_function(
            "v=>document.querySelector('progress').value > v", arg=value
        )
        page.locator(".filmstrip button").nth(3).click()
        assert page.locator(".canvas .tile").count() == 24
        assert page.locator(".canvas svg").evaluate(
            "svg=>svg.getAnimations({subtree:true}).length>=24"
        )
    else:
        center(page.locator(".process li").first)
        page.locator(".mini").first.tap()
        assert page.locator(".process li").first.evaluate(
            "el=>el.getAnimations({subtree:true}).length>0"
        )
    center(page.locator("#families"))
    for _ in range(2):
        page.locator(".redraw").click()
        assert page.locator(".branches").evaluate(
            "el=>el.getAnimations({subtree:true}).length>100"
        )
    page.emulate_media(reduced_motion="reduce")
    page.wait_for_function("!document.querySelector('.building')")
    assert page.locator(".replay:visible").count() == 0


def check_framework(page):
    # The one-vs-many reading example and five steps are each complete on
    # one canvas. Mobile swaps in the stacked artwork, without hiding steps.
    steps = page.locator("#method .process li:visible a")
    assert steps.evaluate_all("items => items.map(item => item.hash)") == [
        f"#step-{n}" for n in range(1, 6)
    ]
    for section, name in (("abstract", "context"), ("method", "method")):
        selector = f"#{section} picture > img"
        center(page.locator(selector))
        page.wait_for_function(
            """([selector, name]) => {
                const img = document.querySelector(selector);
                const mobile = matchMedia("(max-width: 760px)").matches;
                return img.complete && img.naturalWidth > 0 &&
                  img.currentSrc.endsWith("/" + name + (mobile ? "-mobile" : "") + ".svg#still");
            }""",
            arg=[selector, name],
        )
    assert page.locator(".replay:visible").count() == 0


def check_home_motion(page):
    page.emulate_media(reduced_motion="no-preference")
    # Start a new page to exercise the once-per-section intersection observer.
    page.goto(page.url)
    center(page.locator("#examples .replay"))
    page.locator("#examples .replay").click()
    assert page.locator("#examples").evaluate(
        "el => el.getAnimations({subtree:true}).some(a => a.animationName === 'highlight')"
    )
    for section in ("abstract", "method"):
        selector = f"#{section} picture > img"
        center(page.locator(selector))
        page.wait_for_function(
            "s => document.querySelector(s).currentSrc.includes('?play=')", arg=selector
        )
        if section == "abstract":
            # Seeing the next heading should not start the next drawing.
            assert page.locator("#method img").evaluate(
                "img => img.currentSrc.endsWith('#still')"
            )
        src = page.locator(selector).evaluate("img => img.currentSrc")
        page.locator(f"#{section} .replay").click()
        page.wait_for_function(
            """([s, src]) => {
                const img = document.querySelector(s);
                return img.complete && img.naturalWidth && img.currentSrc !== src &&
                  img.currentSrc.includes('?play=');
            }""",
            arg=[selector, src],
        )
    assert page.locator("#method .process").evaluate(
        """steps => steps.getAnimations({subtree: true})
        .filter(a => a.animationName === 'stage-line').length === 5"""
    )
    page.emulate_media(reduced_motion="reduce")
    expect(page.locator(".replay:visible")).to_have_count(0)


def check_overlay(panel, count):
    expect(panel.locator("[data-tip]")).to_have_count(count)
    # If the overlay drifts, the tooltip names a different model than the pointer.
    bounds = panel.locator("img, .paper-hits").evaluate_all(
        "els => els.map(e => e.getBoundingClientRect().toJSON())"
    )
    image, overlay = bounds
    assert all(abs(image[k] - overlay[k]) < 1 for k in ("x", "y", "width", "height")), (
        bounds
    )


def check_home_plots(page):
    panels = page.locator("main .paper-art[data-plot]")
    assert panels.evaluate_all("panels => panels.map(p => p.dataset.plot)") == list(
        PLOTS
    )
    for name, (count, *labels) in PLOTS.items():
        panel = page.locator(f'main .paper-art[data-plot="{name}"]')
        image = panel.locator(":scope > img")
        assert image.get_attribute("src").endswith("/" + name + ".svg")
        if name.startswith("evolution-"):
            expect(panel.locator(".ev-cell")).to_have_count(count)
            expect(panel.locator(".ev-model")).to_have_count(count // 3)
            assert panel.locator(".ev-column > b").all_text_contents() == [
                "Model",
                "Lexical",
                "Sentence",
                "Paragraph",
            ]
            check_tip(
                page,
                panel.locator(".ev-model").first,
                "Lexical",
                "Sentence",
                "Paragraph",
                "AMW",
            )
            target = panel.locator(".ev-cell").first
        else:
            center(panel)
            if page.viewport_size["width"] < 1200:
                expect(panel.locator(".paper-panel")).to_have_count(
                    {
                        "families": 6,
                        "similarity": 7,
                        "benchmarks": 5,
                        "domains": 4,
                        "deslopping": 3,
                    }[name]
                )
                expect(panel.locator(".paper-panel [data-tip]")).to_have_count(count)
            else:
                image.evaluate("im => im.decode()")
                check_overlay(panel, count)
            target = panel.locator(f'[data-tip][aria-label*="{labels[0]}"]').first
            if name == "families":
                target = target.locator(".label-hit")
        check_tip(page, target, *labels)
        check_viewer(page, panel.locator("..").locator("a.zoom"), count)


def check_plot_layout(page):
    # A short experiment should not leave an empty space above its caption.
    gaps = page.locator(".evolution figure").evaluate_all("""els => els.map(el =>
        el.querySelector('figcaption').getBoundingClientRect().top -
        el.querySelector('.ev-plot').getBoundingClientRect().bottom)""")
    assert len(gaps) == 3 and all(0 < gap <= 24 for gap in gaps), gaps
    assert page.locator(".ev-model, .ev-column > b").evaluate_all("""els => els.every(el =>
        el.clientHeight + 1 >= el.scrollHeight && el.clientWidth + 1 >= el.scrollWidth &&
        parseFloat(getComputedStyle(el).fontSize) >= 12)"""), page.viewport_size
    # Check each figure, not just its containing section, for leaked width limits.
    assert page.locator("#findings figure, #deslopping figure").evaluate_all(
        "els => els.every(e => Math.abs(e.offsetWidth-e.parentElement.offsetWidth) <= 1)"
    )
    desktop = page.viewport_size["width"] >= 1200
    expect(page.locator(".paper-slices")).to_have_count(0 if desktop else 5)
    expect(page.locator("main [data-tip]")).to_have_count(
        sum(r[0] for r in PLOTS.values()) + 19
    )


def check_home_sizes(page):
    # At large widths all major diagrams share the example row's
    # horizontal space and every intervention can be read together.
    left = page.locator("#examples").bounding_box()["x"]
    for name in ("method", "findings", "evolution", "deslopping"):
        heading = page.locator(f"#{name} h2")
        assert abs(heading.bounding_box()["x"] - left) < 2, name
        assert heading.evaluate("e => getComputedStyle(e).textAlign") in (
            "left",
            "start",
        )
    rows = page.locator("#evolution figcaption").evaluate_all(
        "items => items.map(i => i.getBoundingClientRect().y)"
    )
    assert len(rows) == 3 and max(rows) - min(rows) < 2, rows
    for w in (320, 375, 570, 760, 761, 860, 1024, 1199, 1200, 1440, 1920):
        page.set_viewport_size({"width": w, "height": 850})
        check_layout(page)
        check_framework(page)
        check_plot_layout(page)
    page.set_viewport_size({"width": 1360, "height": 850})


def check_home(page):
    ids = page.locator("[id]").evaluate_all("els => els.map(e => e.id)")
    assert len(set(ids)) == len(ids), ids
    check_layout(page)
    cards = page.locator(".example")
    assert cards.count() == 3
    for card, count, ratio in zip(
        cards.all(), [3, 3, 2], ["1,128×", "42.96×", "142.38×"], strict=True
    ):
        assert card.locator("blockquote:visible").count() == count
        assert card.locator("strong").inner_text() == ratio
    assert page.locator(".example.lexical mark").all_text_contents() == ["—"] * 4
    check_framework(page)
    check_home_plots(page)
    check_plot_layout(page)
    assert page.locator('nav a[href="analysis.html"]').count() == 1


def check_analysis_sizes(page):
    for tablet_width in (511, 570, 571, 768, 860, 861, 940, 1024):
        page.set_viewport_size({"width": tablet_width, "height": 850})
        check_width(page)
        page.wait_for_function(
            "document.querySelector('.player').hidden === (innerWidth <= 860)"
        )
        assert page.locator(".walkthrough img:visible").count() == 5
        if 570 < tablet_width <= 860:
            assert page.locator(".process li").evaluate_all(
                """steps => steps.every(step =>
                step.querySelector("p").getBoundingClientRect().left >=
                step.querySelector("img").getBoundingClientRect().right)"""
            )


def check_analysis(page):
    check_width(page)
    check_edges(
        page,
        ".title p, .contents, .block > h2, .block > p, .pairs p, .overview",
        ".walkthrough, .chart",
    )
    for i, count in enumerate([1, 3]):
        page.locator(".reader button").nth(i).click()
        assert page.locator(".passages blockquote:visible").count() == count
        assert page.locator(".judgement:visible").count() == 1
    check_methods(page)

    assert page.locator(".chart:visible").count() == 9
    assert page.locator(".chart + .overview").count() == 9
    for link in page.locator(".chart + .overview").all():
        check_viewer(page, link)
    check_tree(page)
    check_tip(page, page.locator(".scores div").first, "Kimi K3", "0.79", "1 of 72")
    assert page.locator("#similarity option").count() == 12
    for i in range(12):
        page.locator("#similarity select").select_option(index=i)
        assert page.locator(".scores b:visible").count() == 18
    for button, count in zip(
        page.locator("#benchmarks button").all(), [16, 16, 11, 9, 10], strict=True
    ):
        button.click()
        assert page.locator("#benchmarks circle").count() == count
    check_tip(
        page,
        page.locator("#benchmarks circle").first,
        "Vision",
        "Slop rank",
        "Benchmark rank",
    )
    assert page.locator(".swarm-row i:not(.diamond)[data-tip]").count() == 204
    check_tip(page, page.locator(".swarm-row i").first, "≈ 2.48×")
    check_tip(
        page, page.locator(".per-domain .pair-row").first, "Student Essay", "Model mean"
    )
    check_tip(
        page, page.locator(".pairs .pair-row").first, "Qwen 3.5 2B", "Change", "≈"
    )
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
    check_tip(
        page,
        page.locator("#counts .count-row").first,
        "GPT-5.6 Sol",
        "ODP",
        "Newly selected",
    )
    check_tip(
        page, page.locator("#distances svg rect").first, "GPT-5.6 Sol", "AMW", "MMD"
    )
    check_motion(page)


def check_blog(page):
    check_layout(page)
    check_edges(page, ".title p, .story h2, .story p, .story .structure", ".comparison")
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
                    viewport={"width": width, "height": 850},
                    reduced_motion="reduce",
                    has_touch=width < 760,
                )
                page.set_default_timeout(8000)
                errors = []
                page.on("pageerror", errors.append)
                page.goto(args.url)
                check_home(page)
                if width == 1360:
                    check_home_sizes(page)
                check_home_motion(page)
                page.locator('#method a[href="analysis.html#step-3"]').click()
                page.wait_for_url("**/analysis.html#step-3")
                expect(page.locator("#step-3")).to_be_in_viewport()
                if width > 860:
                    expect(page.locator(".player h3")).to_have_text(
                        "Pattern extraction"
                    )
                page.locator('nav a[href="blog.html"]').click()
                page.wait_for_url("**/blog.html")
                check_blog(page)
                page.locator('nav a[href="analysis.html"]').click()
                page.wait_for_url("**/analysis.html")
                check_analysis(page)
                if width == 1360:
                    check_analysis_sizes(page)
                assert not errors, errors
                page.close()
                print(f"{engine.name} at {width}px passed")
            browser.close()


if __name__ == "__main__":
    main()
