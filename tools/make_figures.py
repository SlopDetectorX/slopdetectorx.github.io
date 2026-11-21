#!/usr/bin/env python3
"""Generate the animated figures of the SlopDetector site (and of the code repository's README).

One figure per result of the paper. The numbers come from figure_data.json, taken from the paper's figures and
tables. Plain SVG animated with CSS keyframes only: they play inside an <img> (no script), follow the viewer's
light or dark theme, and show their final frame to viewers who ask for reduced motion.

    python tools/make_figures.py          # writes assets/figures/*.svg
"""

from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets" / "figures"
DATA = json.loads((HERE / "figure_data.json").read_text(encoding="utf-8"))
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
SERIF = "Georgia, 'Times New Roman', serif"

THEME = """
  :root {
    --bg: #ffffff; --card: #f6f8fa; --line: #d0d7de; --text: #1f2328; --muted: #59636e; --faint: #eaeef2;
    --lexical: #9a6700; --sentence: #0969da; --paragraph: #8250df; --human: #8c959f;
    --lexical-soft: #fff1b8; --sentence-soft: #d6ebff; --paragraph-soft: #efe2ff;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #0d1117; --card: #161b22; --line: #30363d; --text: #e6edf3; --muted: #9198a1; --faint: #21262d;
      --lexical: #d29922; --sentence: #4493f8; --paragraph: #a371f7; --human: #6e7681;
      --lexical-soft: #3a2e0b; --sentence-soft: #12304f; --paragraph-soft: #2e2150;
    }
  }
  text { font-family: FONT; fill: var(--text); }
  .serif { font-family: SERIF; }
  .muted { fill: var(--muted); }
  .card { fill: var(--card); stroke: var(--line); stroke-width: 1.2; }
  .grow { transform-box: fill-box; transform-origin: left center; }
  .pop { transform-box: fill-box; transform-origin: center; }
  @media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
""".replace("FONT", FONT).replace("SERIF", SERIF)

LEVEL_LABEL = {"lexical": "Lexical", "sentence": "Sentence", "paragraph": "Paragraph"}


# ---- helpers ---------------------------------------------------------------------------------------------
class Timeline:
    """CSS keyframe animations sharing one loop period. Each call returns a class name to put on an element.

    An element's own attributes are its final state (what a static renderer or reduced motion shows);
    the keyframes only add the frames in which it is hidden or still moving."""

    def __init__(self, period: float, prefix: str):
        self.period, self.prefix, self.rules = period, prefix, []

    def add(self, stops: list[tuple[float, str]]) -> str:
        name = f"{self.prefix}{len(self.rules)}"
        frames = " ".join(f"{100 * min(max(t, 0), self.period) / self.period:.2f}% {{ {d} }}" for t, d in stops)
        self.rules.append(
            f"@keyframes {name}k {{ {frames} }}\n  .{name} {{ animation: {name}k {self.period}s linear infinite; }}"
        )
        return name

    def show(
        self,
        start: float,
        end: float | None = None,
        off: str = "opacity: 0",
        on: str = "opacity: 1",
        fade: float = 0.35,
    ) -> str:
        """Hidden, then shown from `start` until `end` (default: the loop's closing fade)."""
        end = self.period - 0.6 if end is None else end
        return self.add([(0, off), (start, off), (start + fade, on), (end, on), (end + fade, off), (self.period, off)])

    def grow(
        self, start: float, dur: float, prop: str = "transform", a: str = "scaleX(0)", b: str = "scaleX(1)"
    ) -> str:
        """Animate `prop` from a to b over [start, start + dur], hold, and reset during the closing fade."""
        end = self.period - 0.6
        return self.add(
            [
                (0, f"{prop}: {a}"),
                (start, f"{prop}: {a}"),
                (start + dur, f"{prop}: {b}"),
                (end, f"{prop}: {b}"),
                (end + 0.35, f"{prop}: {a}"),
                (self.period, f"{prop}: {a}"),
            ]
        )

    def css(self) -> str:
        return "\n  ".join(self.rules)


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def text_width(text: str, size: float, bold: bool = False, serif: bool = False) -> float:
    """Approximate rendered width; layout only needs to be close, and textLength pins it where it matters."""
    w = 0.0
    for ch in text:
        if ch in "il.,:;'|!·’“”()":
            w += 0.28
        elif ch == " ":
            w += 0.28
        elif ch in "mwMW—":
            w += 0.85
        elif ch.isupper():
            w += 0.66
        elif ch.isdigit():
            w += 0.56
        else:
            w += 0.52
    return w * size * (1.06 if bold else 1.0) * (0.98 if serif else 1.0)


def svg(width: int, height: int, title: str, css: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" aria-label="{esc(title)}">\n<title>{esc(title)}</title>\n'
        f'<defs><marker id="head" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" style="fill: var(--muted)"/></marker></defs>\n'
        f"<style>{THEME}\n  {css}\n</style>\n"
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" style="fill: var(--bg); stroke: var(--line)"/>\n'
        f"{body}\n</svg>\n"
    )


def header(title: str, sub: str) -> str:
    return (
        f'<text x="28" y="38" font-size="20" font-weight="700">{esc(title)}</text>\n'
        f'<text x="28" y="60" font-size="13" class="muted">{esc(sub)}</text>\n'
    )


def fmt_pct(count: int, total: int) -> str:
    return f"{100 * count / total:.2f}%"


# ---- 1. overview -----------------------------------------------------------------------------------------
def overview() -> str:
    W, H, T = 1000, 330, 10.0
    tl = Timeline(T, "o")
    body = [
        header(
            "How SlopDetector works",
            "Same prompts → three levels → patterns models overuse → one vector per source → distance to Human",
        )
    ]
    cw, ch, y0 = 172, 222, 84
    gap = (W - 2 * 24 - 5 * cw) / 4
    xs = [24 + i * (cw + gap) for i in range(5)]
    titles = ["Same prompts", "Three levels", "Overused patterns", "Pattern vectors", "Compare to Human"]
    step = 1.55
    starts = [0.3 + i * step for i in range(5)]

    for i, (x, title) in enumerate(zip(xs, titles)):
        body.append(f'<rect x="{x}" y="{y0}" width="{cw}" height="{ch}" rx="10" class="card"/>')
        ring = tl.add(
            [
                (0, "opacity: 0"),
                (starts[i], "opacity: 0"),
                (starts[i] + 0.25, "opacity: 1"),
                (starts[i] + step, "opacity: 1"),
                (starts[i] + step + 0.25, "opacity: 0"),
                (T, "opacity: 0"),
            ]
        )
        body.append(
            f'<rect x="{x}" y="{y0}" width="{cw}" height="{ch}" rx="10" class="{ring}" '
            f'style="fill: none; stroke: var(--sentence); stroke-width: 2.2; opacity: 0"/>'
        )
        body.append(
            f'<circle cx="{x + 18}" cy="{y0 + 20}" r="10" style="fill: none; stroke: var(--muted)"/>'
            f'<text x="{x + 18}" y="{y0 + 24.5}" font-size="12" text-anchor="middle" class="muted">{i + 1}</text>'
            f'<text x="{x + 34}" y="{y0 + 25}" font-size="13.5" font-weight="600">{title}</text>'
        )
        if i < 4:
            ax0, ax1, ay = x + cw + 4, xs[i + 1] - 4, y0 + ch / 2
            body.append(
                f'<line x1="{ax0}" y1="{ay}" x2="{ax1}" y2="{ay}" style="stroke: var(--muted); stroke-width: 1.6" marker-end="url(#head)"/>'
            )
            t = starts[i] + step - 0.45
            dot = tl.add(
                [
                    (0, "opacity: 0; transform: translateX(0px)"),
                    (t, "opacity: 0; transform: translateX(0px)"),
                    (t + 0.05, "opacity: 1; transform: translateX(0px)"),
                    (t + 0.5, f"opacity: 1; transform: translateX({ax1 - ax0 - 8:.1f}px)"),
                    (t + 0.55, f"opacity: 0; transform: translateX({ax1 - ax0 - 8:.1f}px)"),
                    (T, "opacity: 0"),
                ]
            )
            body.append(
                f'<circle cx="{ax0 + 2}" cy="{ay}" r="4.5" class="{dot}" style="fill: var(--sentence); opacity: 0"/>'
            )

    # 1: prompts, model and human responses
    x, cx = xs[0], xs[0] + cw / 2
    body.append(
        f'<rect x="{cx - 26}" y="{y0 + 46}" width="52" height="30" rx="5" style="fill: var(--bg); stroke: var(--line)"/>'
        f'<text x="{cx}" y="{y0 + 66}" font-size="13" text-anchor="middle" class="serif">q</text>'
    )
    body.append(
        f'<path d="M{cx},{y0 + 78} L{cx - 40},{y0 + 104} M{cx},{y0 + 78} L{cx + 40},{y0 + 104}" style="stroke: var(--line); stroke-width: 1.4; fill: none"/>'
    )
    for k, color in enumerate(["--lexical", "--sentence", "--paragraph"]):
        a = tl.show(starts[0] + 0.15 * k)
        body.append(
            f'<rect x="{cx - 66 + 8 * k}" y="{y0 + 108 + 7 * k}" width="40" height="48" rx="4" class="{a}" '
            f'style="fill: var(--bg); stroke: var({color}); stroke-width: 1.4"/>'
        )
    a = tl.show(starts[0] + 0.45)
    body.append(
        f'<rect x="{cx + 22}" y="{y0 + 115}" width="40" height="48" rx="4" class="{a}" style="fill: var(--bg); stroke: var(--human); stroke-width: 1.4"/>'
    )
    body.append(
        f'<text x="{cx - 38}" y="{y0 + 190}" font-size="12" text-anchor="middle">Models</text>'
        f'<text x="{cx + 42}" y="{y0 + 190}" font-size="12" text-anchor="middle">Human</text>'
        f'<text x="{cx}" y="{y0 + 208}" font-size="11" text-anchor="middle" class="muted">answers to the same prompts</text>'
    )

    # 2: three levels
    x = xs[1]
    rows = [
        ("lexical", "Aa", "words, phrases, —"),
        ("sentence", "≡", "constructions"),
        ("paragraph", "¶", "layout sequences"),
    ]
    for k, (lv, icon, note) in enumerate(rows):
        yy = y0 + 62 + 50 * k
        a = tl.show(starts[1] + 0.25 * k)
        body.append(
            f'<g class="{a}"><rect x="{x + 14}" y="{yy}" width="{cw - 28}" height="40" rx="7" style="fill: var({"--" + lv}-soft)"/>'
            f'<text x="{x + 30}" y="{yy + 25}" font-size="15" font-weight="700" style="fill: var(--{lv})">{icon}</text>'
            f'<text x="{x + 56}" y="{yy + 18}" font-size="13" font-weight="600">{LEVEL_LABEL[lv]}</text>'
            f'<text x="{x + 56}" y="{yy + 33}" font-size="11" class="muted">{note}</text></g>'
        )

    # 3: overused patterns
    x = xs[2]
    body.append(
        f'<text x="{x + cw / 2}" y="{y0 + 58}" font-size="11" text-anchor="middle" class="muted">kept when ratio ≥ 10×, q ≤ 0.05</text>'
    )
    pills = [("lexical", "— (em dash)"), ("sentence", "She opened her mouth…"), ("paragraph", "divider → short → long")]
    for k, (lv, label) in enumerate(pills):
        yy = y0 + 70 + 44 * k
        a = tl.show(starts[2] + 0.3 * k, off="opacity: 0; transform: scale(0.85)", on="opacity: 1; transform: scale(1)")
        body.append(
            f'<g class="{a} pop"><rect x="{x + 12}" y="{yy}" width="{cw - 24}" height="32" rx="16" '
            f'style="fill: var(--{lv}-soft); stroke: var(--{lv}); stroke-width: 1.2"/>'
            f'<text x="{x + cw / 2}" y="{yy + 20.5}" font-size="11.5" text-anchor="middle" font-weight="600">{esc(label)}</text></g>'
        )
    body.append(
        f'<text x="{x + cw / 2}" y="{y0 + 208}" font-size="11" text-anchor="middle" class="muted">per domain and pooled (All)</text>'
    )

    # 4: pattern vectors
    x = xs[3]
    names = ["m1", "m2", "m3", "Human"]
    vals = [
        [0.9, 0.2, 0.7, 0.5, 0.8, 0.3],
        [0.3, 0.8, 0.2, 0.9, 0.4, 0.6],
        [0.6, 0.5, 0.9, 0.2, 0.7, 0.8],
        [0.05, 0.08, 0.04, 0.06, 0.03, 0.07],
    ]
    colors = ["--lexical", "--lexical", "--sentence", "--sentence", "--paragraph", "--paragraph"]
    for r, (nm, row) in enumerate(zip(names, vals)):
        yy = y0 + 56 + 34 * r + (8 if r == 3 else 0)
        body.append(
            f'<text x="{x + 52}" y="{yy + 17}" font-size="12" text-anchor="end" class="{"muted" if r == 3 else ""}">{nm}</text>'
        )
        for c, v in enumerate(row):
            a = tl.show(starts[3] + 0.08 * c + 0.05 * r)
            col = "--human" if r == 3 else colors[c]
            body.append(
                f'<rect x="{x + 60 + 17 * c}" y="{yy + 3}" width="14" height="22" rx="2.5" class="{a}" '
                f'style="fill: var({col}); fill-opacity: {0.18 + 0.82 * v:.2f}"/>'
            )
    body.append(
        f'<text x="{x + cw / 2}" y="{y0 + 208}" font-size="11" text-anchor="middle" class="muted">share of responses with each pattern</text>'
    )

    # 5: compare
    x = xs[4]
    body.append(
        f'<text x="{x + cw / 2}" y="{y0 + 62}" font-size="15" text-anchor="middle" class="serif" font-style="italic">Dist(m, Human)</text>'
    )
    for k, (nm, frac) in enumerate([("m2", 0.32), ("m1", 0.58), ("m3", 0.86)]):
        yy = y0 + 86 + 34 * k
        g = tl.grow(starts[4] + 0.2 * k, 0.6)
        body.append(
            f'<text x="{x + 34}" y="{yy + 15}" font-size="12" text-anchor="end">{nm}</text>'
            f'<rect x="{x + 42}" y="{yy + 3}" width="{(cw - 60) * frac:.1f}" height="16" rx="3" class="{g} grow" style="fill: var(--sentence); fill-opacity: 0.8"/>'
        )
    body.append(
        f'<text x="{x + cw / 2}" y="{y0 + 196}" font-size="11" text-anchor="middle" class="muted">rankings · family trees</text>'
        f'<text x="{x + cw / 2}" y="{y0 + 211}" font-size="11" text-anchor="middle" class="muted">AMW · MMD · Overall</text>'
    )
    return svg(
        W,
        H,
        "How SlopDetector works: the same prompts are answered by models and humans; responses are split into "
        "lexical, sentence and paragraph units; patterns that models overuse relative to humans are kept; each "
        "source becomes a vector of pattern frequencies; and the vectors are compared with the human one.",
        tl.css(),
        "\n".join(body),
    )


# ---- 2. patterns -----------------------------------------------------------------------------------------
def patterns() -> str:
    W, H, T = 1000, 520, 10.0
    tl = Timeline(T, "p")
    body = [
        header(
            "Patterns models overuse, at three levels",
            "Creative Writing, 10,000 responses per source, with the model/human frequency ratio (paper Figure 1).",
        )
    ]
    cw, chh = 466, 202
    pos = [(24, 80), (510, 80), (24, 298), (510, 298)]
    order = [0, 3, 2, 1]  # lexical, paragraph / sentence, sentence (as in the paper)
    for slot, idx in enumerate(order):
        p = DATA["patterns"][idx]
        lv = p["level"]
        x, y = pos[slot]
        t0 = 0.3 + 0.9 * slot
        card = tl.show(t0, off="opacity: 0; transform: translateY(8px)", on="opacity: 1; transform: translateY(0px)")
        g = [
            f'<g class="{card}">',
            f'<rect x="{x}" y="{y}" width="{cw}" height="{chh}" rx="10" class="card"/>',
            f'<rect x="{x}" y="{y}" width="5" height="{chh}" rx="2" style="fill: var(--{lv})"/>',
            f'<text x="{x + 20}" y="{y + 26}" font-size="11" font-weight="700" letter-spacing="1" style="fill: var(--{lv})">{LEVEL_LABEL[lv].upper()}</text>',
            f'<text x="{x + cw - 18}" y="{y + 26}" font-size="12" text-anchor="end" class="muted">{esc(p["model"])} vs. Human</text>',
        ]
        name = p["name"]
        size = 15 if text_width(name, 15, serif=True) < cw - 40 else 13.5
        g.append(
            f'<text x="{x + 20}" y="{y + 51}" font-size="{size}" font-weight="600" class="serif" font-style="italic">{esc(name)}</text>'
        )
        # bars
        bx, bw = x + 74, cw - 74 - 262
        for k, (who, count, color) in enumerate(
            [("Model", p["model_count"], f"--{lv}"), ("Human", p["human_count"], "--human")]
        ):
            yy = y + 70 + 26 * k
            frac = count / p["total"]
            grow = tl.grow(t0 + 0.4 + 0.15 * k, 0.9)
            g.append(
                f'<text x="{x + 20}" y="{yy + 13}" font-size="12">{who}</text>'
                f'<rect x="{bx}" y="{yy + 1}" width="{bw}" height="16" rx="3" style="fill: var(--faint)"/>'
                f'<rect x="{bx}" y="{yy + 1}" width="{max(bw * frac, 2):.1f}" height="16" rx="3" class="{grow} grow" style="fill: var({color})"/>'
                f'<text x="{bx + bw + 8}" y="{yy + 13}" font-size="12" font-weight="600">{fmt_pct(count, p["total"])}</text>'
                f'<text x="{bx + bw + 58}" y="{yy + 13}" font-size="10.5" class="muted">{count:,}</text>'
            )
        # lift
        lift = tl.show(t0 + 1.5, off="opacity: 0; transform: scale(0.6)", on="opacity: 1; transform: scale(1)")
        g.append(
            f'<text x="{x + cw - 18}" y="{y + 76}" font-size="11" text-anchor="end" class="muted">Model/Human</text>'
            f'<text x="{x + cw - 18}" y="{y + 106}" font-size="25" font-weight="700" text-anchor="end" class="{lift} pop" '
            f'style="fill: var(--{lv})">{p["lift"]}×</text>'
        )
        # example
        ey = y + 150
        g.append(f'<line x1="{x + 20}" y1="{ey - 16}" x2="{x + cw - 18}" y2="{ey - 16}" style="stroke: var(--line)"/>')
        if lv == "paragraph":
            g.extend(paragraph_example(tl, x + 20, ey - 6, cw - 40, t0 + 1.0))
        else:
            g.extend(sentence_example(tl, p["example"], lv, x + 20, ey + 14, t0 + 1.0))
        g.append("</g>")
        body.append("\n".join(g))
    return svg(
        W,
        H,
        "Four patterns from the paper's Figure 1, Creative Writing: the em dash in 99.23% of Kimi K3 stories vs "
        "2.31% of human ones (42.96 times); a divider, a short paragraph and two longer paragraphs in 34.17% of "
        "Claude Opus 5 stories vs 0.24% (142.38 times); 'When he finished, she was quiet for a long time' in 1,128 "
        "Claude Opus 5.5 stories vs 1 human story (1,128 times); 'For a moment, neither of us spoke' in 1,178 GPT-6 "
        "Astra stories vs 2 (589 times).",
        tl.css(),
        "\n".join(body),
    )


def sentence_example(tl: Timeline, parts: list[str], lv: str, x: float, y: float, t: float) -> list[str]:
    """Example text in which every odd part is the matched pattern; the match lights up in the level's color.

    One <text> with <tspan>s, so the layout never depends on font metrics."""
    spans = []
    for k, part in enumerate(parts):
        if not part:
            continue
        if k % 2 == 1:
            lit = tl.add(
                [
                    (0, "fill: var(--text)"),
                    (t, "fill: var(--text)"),
                    (t + 0.5, f"fill: var(--{lv})"),
                    (tl.period - 0.6, f"fill: var(--{lv})"),
                    (tl.period - 0.25, "fill: var(--text)"),
                    (tl.period, "fill: var(--text)"),
                ]
            )
            spans.append(
                f'<tspan class="{lit}" font-weight="700" text-decoration="underline" style="fill: var(--{lv})">{esc(part)}</tspan>'
            )
        else:
            spans.append(f"<tspan>{esc(part)}</tspan>")
    return [f'<text x="{x}" y="{y}" font-size="12.5" class="serif" xml:space="preserve">{"".join(spans)}</text>']


def paragraph_example(tl: Timeline, x: float, y: float, w: float, t: float) -> list[str]:
    """A response's layout: divider, one short paragraph, two longer ones, with the matched blocks highlighted."""
    out = []
    sweep = tl.show(t, off="opacity: 0", on="opacity: 1")
    bw = w * 0.5
    out.append(
        f'<rect x="{x - 6}" y="{y - 2}" width="{bw + 12:.1f}" height="44" rx="5" class="{sweep}" style="fill: var(--paragraph-soft)"/>'
    )
    out.append(
        f'<line x1="{x}" y1="{y + 5}" x2="{x + bw:.1f}" y2="{y + 5}" style="stroke: var(--paragraph); stroke-width: 2"/>'
    )
    out.append(f'<rect x="{x}" y="{y + 11}" width="{bw * 0.18:.1f}" height="6" rx="2" style="fill: var(--paragraph)"/>')
    for k in range(2):
        out.append(
            f'<rect x="{x}" y="{y + 22 + 9 * k}" width="{bw:.1f}" height="6" rx="2" style="fill: var(--paragraph); fill-opacity: 0.6"/>'
        )
    lx = x + bw + 18
    for k, label in enumerate(["---", "So.", "The thing you have to understand…"]):
        out.append(
            f'<text x="{lx:.1f}" y="{y + 9 + 14 * k}" font-size="11.5" class="serif" font-style="italic">{esc(label)}</text>'
        )
    return out


# ---- 3. ranks --------------------------------------------------------------------------------------------
def ranks() -> str:
    W, H, T = 1000, 560, 12.0
    tl = Timeline(T, "r")
    R = DATA["ranks"]
    models = R["models"]
    n = len(models)
    body = [
        header(
            "The model closest to Human depends on the level",
            f"Rank of each model's distance to Human among {n} selected models; 1 = closest (paper Figure 8).",
        )
    ]
    cols = [355, 500, 645]
    top, dy = 118, 21
    ry = lambda r: top + (r - 1) * dy  # noqa: E731
    for c, lv in zip(cols, R["levels"]):
        body.append(
            f'<text x="{c}" y="{top - 26}" font-size="13" font-weight="700" text-anchor="middle" '
            f'style="fill: var(--{lv.lower()})">{lv}</text>'
        )
        body.append(
            f'<line x1="{c}" y1="{top - 10}" x2="{c}" y2="{ry(n) + 10}" style="stroke: var(--faint); stroke-width: 18; stroke-linecap: round"/>'
        )
    for r in range(1, n + 1):
        body.append(
            f'<text x="{cols[0] - 30}" y="{ry(r) + 4}" font-size="10" text-anchor="end" class="muted">{r}</text>'
        )
    # every model in gray
    for name, *rk in models:
        pts = " ".join(f"{c},{ry(v)}" for c, v in zip(cols, rk))
        body.append(f'<polyline points="{pts}" style="fill: none; stroke: var(--line); stroke-width: 1.6"/>')
        body.append(
            f'<text x="{cols[0] - 48}" y="{ry(rk[0]) + 4}" font-size="12" text-anchor="end" class="muted">{esc(name)}</text>'
        )
        body.append(f'<text x="{cols[-1] + 22}" y="{ry(rk[-1]) + 4}" font-size="12" class="muted">{esc(name)}</text>')
        for c, v in zip(cols, rk):
            body.append(f'<circle cx="{c}" cy="{ry(v)}" r="4" style="fill: var(--human)"/>')
    # spotlights: one model per level, each closest at that level
    slot = (T - 0.6) / len(R["spotlight"])
    level_keys = ["lexical", "sentence", "paragraph"]
    for k, sname in enumerate(R["spotlight"]):
        name, *rk = next(m for m in models if m[0] == sname)
        color = f"--{level_keys[rk.index(1)]}"
        a = tl.show(0.3 + k * slot, 0.3 + (k + 1) * slot - 0.45)
        pts = " ".join(f"{c},{ry(v)}" for c, v in zip(cols, rk))
        g = [
            f'<g class="{a}">',
            f'<polyline points="{pts}" style="fill: none; stroke: var({color}); stroke-width: 3.2; stroke-linejoin: round"/>',
        ]
        for c, v in zip(cols, rk):
            g.append(
                f'<circle cx="{c}" cy="{ry(v)}" r="10" style="fill: var({color})"/>'
                f'<text x="{c}" y="{ry(v) + 4}" font-size="11" font-weight="700" text-anchor="middle" style="fill: var(--bg)">{v}</text>'
            )
        g.append(
            f'<rect x="{cols[0] - 52 - text_width(name, 12, True):.1f}" y="{ry(rk[0]) - 10}" width="{text_width(name, 12, True) + 8:.1f}" height="20" rx="4" style="fill: var(--bg)"/>'
            f'<text x="{cols[0] - 48}" y="{ry(rk[0]) + 4}" font-size="12" font-weight="700" text-anchor="end" style="fill: var({color})">{esc(name)}</text>'
            f'<rect x="{cols[-1] + 18}" y="{ry(rk[-1]) - 10}" width="{text_width(name, 12, True) + 8:.1f}" height="20" rx="4" style="fill: var(--bg)"/>'
            f'<text x="{cols[-1] + 22}" y="{ry(rk[-1]) + 4}" font-size="12" font-weight="700" style="fill: var({color})">{esc(name)}</text>'
        )
        g.append("</g>")
        body.append("\n".join(g))
        lv_best = R["levels"][rk.index(1)].lower()
        cap = tl.show(0.3 + k * slot, 0.3 + (k + 1) * slot - 0.45)
        body.append(
            f'<text x="{W / 2}" y="{H - 22}" font-size="13" text-anchor="middle" class="{cap}" style="opacity: 0">'
            f'<tspan font-weight="700" style="fill: var({color})">{esc(name)}</tspan> is closest at the {lv_best} level; '
            f'its ranks are {", ".join(f"{v}" for v in rk)} at the lexical, sentence and paragraph levels.</text>'
        )
    hide = tl.add([(0, "opacity: 0"), (T, "opacity: 0")])
    best = [f"{s} ({R['levels'][next(m for m in models if m[0] == s)[1:].index(1)].lower()})" for s in R["spotlight"]]
    body.append(
        f'<text x="{W / 2}" y="{H - 22}" font-size="13" text-anchor="middle" class="{hide}">'
        f'Closest to Human: {", ".join(best[:-1])} and {best[-1]}.</text>'
    )
    return svg(
        W,
        H,
        "Ranks of 20 models by distance to Human at the lexical, sentence and paragraph levels (paper Figure 8). "
        "Kimi K3 is closest at the lexical level, Grok 4.6 at the sentence level, and OLMo 2 32B Instruct at the "
        "paragraph level.",
        tl.css(),
        "\n".join(body),
    )


# ---- 4. SlopBench: data budget --------------------------------------------------------------------------------------
def slopbench() -> str:
    W, H, T = 1000, 380, 9.0
    tl = Timeline(T, "b")
    B = DATA["budget"]
    body = [
        header(
            "SlopBench: 5% of the data recovers the full-data ranking",
            "Spearman ρ between rankings from a fraction of the data and from all of it, 20 models (paper Figure 15).",
        )
    ]
    x0, x1, y0, y1 = 90, 620, 108, 320
    lo, hi = math.log10(B["percent"][0]), math.log10(B["percent"][-1])
    fx = lambda p: x0 + (math.log10(p) - lo) / (hi - lo) * (x1 - x0)  # noqa: E731
    vlo, vhi = 0.55, 1.0
    fy = lambda v: y1 - (v - vlo) / (vhi - vlo) * (y1 - y0)  # noqa: E731
    for v in (0.6, 0.7, 0.8, 0.9, 1.0):
        body.append(
            f'<line x1="{x0}" y1="{fy(v):.1f}" x2="{x1}" y2="{fy(v):.1f}" style="stroke: var(--faint)"/>'
            f'<text x="{x0 - 10}" y="{fy(v) + 4:.1f}" font-size="11" text-anchor="end" class="muted">{v:.1f}</text>'
        )
    for p in B["percent"]:
        body.append(
            f'<text x="{fx(p):.1f}" y="{y1 + 20}" font-size="11" text-anchor="middle" class="muted">{p}%</text>'
        )
    body.append(
        f'<text x="{(x0 + x1) / 2}" y="{y1 + 42}" font-size="12" text-anchor="middle" class="muted">share of the data (log scale)</text>'
        f'<text x="{x0 - 52}" y="{(y0 + y1) / 2}" font-size="12" text-anchor="middle" class="muted" '
        f'transform="rotate(-90 {x0 - 52} {(y0 + y1) / 2})">Spearman ρ</text>'
    )
    x5 = fx(5)
    band = tl.show(1.2)
    body.append(
        f'<rect x="{x5 - 16:.1f}" y="{y0 - 14}" width="32" height="{y1 - y0 + 22}" rx="6" class="{band}" style="fill: var(--sentence-soft)"/>'
        f'<text x="{x5:.1f}" y="{y0 - 20}" font-size="12" font-weight="700" text-anchor="middle" class="{band}" style="fill: var(--sentence)">SlopBench</text>'
    )
    draw0, draw = 0.4, 2.6
    label_y = {}
    for lv in sorted(("lexical", "sentence", "paragraph"), key=lambda k: -B[k][-1]):
        want = fy(B[lv][-1]) + 4
        label_y[lv] = max(want, max(label_y.values(), default=-1e9) + 15)
    for lv in ("lexical", "sentence", "paragraph"):
        xy = [(fx(p), fy(v)) for p, v in zip(B["percent"], B[lv])]
        pts = " ".join(f"{a:.1f},{b:.1f}" for a, b in xy)
        length = sum(math.dist(xy[i], xy[i + 1]) for i in range(len(xy) - 1)) + 2
        line = tl.grow(draw0, draw, prop="stroke-dashoffset", a=f"{length:.1f}px", b="0px")
        body.append(
            f'<polyline points="{pts}" class="{line}" style="fill: none; stroke: var(--{lv}); '
            f'stroke-width: 2.6; stroke-dasharray: {length:.1f}px; stroke-dashoffset: 0px; stroke-linejoin: round"/>'
        )
        for p, v in zip(B["percent"], B[lv]):
            t = draw0 + draw * (fx(p) - x0) / (x1 - x0)
            dot = tl.show(t, off="opacity: 0; transform: scale(0)", on="opacity: 1; transform: scale(1)", fade=0.2)
            r = 5.5 if p == 5 else 3.5
            body.append(
                f'<circle cx="{fx(p):.1f}" cy="{fy(v):.1f}" r="{r}" class="{dot} pop" style="fill: var(--{lv})"/>'
            )
        body.append(
            f'<text x="{x1 + 10}" y="{label_y[lv]:.1f}" font-size="12" font-weight="600" style="fill: var(--{lv})">{LEVEL_LABEL[lv]}</text>'
        )
    # numbers at 5%
    px = 720
    i5 = B["percent"].index(5)
    t5 = draw0 + draw * (x5 - x0) / (x1 - x0)
    body.append(
        f'<text x="{px}" y="{y0 + 8}" font-size="13" font-weight="700">At 5%</text>'
        f'<text x="{px}" y="{y0 + 28}" font-size="12" class="muted">500 responses per domain, 5,000 per model</text>'
    )
    for k, lv in enumerate(("lexical", "sentence", "paragraph")):
        yy = y0 + 76 + 54 * k
        a = tl.show(
            t5 + 0.6 + 0.3 * k,
            off="opacity: 0; transform: translateX(-10px)",
            on="opacity: 1; transform: translateX(0px)",
        )
        body.append(
            f'<g class="{a}"><text x="{px}" y="{yy}" font-size="30" font-weight="700" style="fill: var(--{lv})">{B[lv][i5]:.3f}</text>'
            f'<text x="{px + 100}" y="{yy - 4}" font-size="13">{LEVEL_LABEL[lv]}</text></g>'
        )
    return svg(
        W,
        H,
        "Spearman correlation between rankings from 1-50% of the data and full-data rankings for 20 models (paper "
        "Figure 15). At 5%, the SlopBench budget, it is 0.917 (lexical), 0.928 (sentence) and 0.935 (paragraph).",
        tl.css(),
        "\n".join(body),
    )


# ---- 5. SlopBank ---------------------------------------------------------------------------------------
def slopbank() -> str:
    W, H, T = 1000, 436, 13.0
    tl = Timeline(T, "k")
    K = DATA["slopbank"]
    body = [
        header(
            "SlopBank: highlight overused patterns in any text",
            "Patterns from the paper's runs, organized by domain. Below: " + K["title"] + " (paper Figure 16).",
        )
    ]
    # document
    dx, dy, dw, dh = 24, 80, 566, 332
    body.append(f'<rect x="{dx}" y="{dy}" width="{dw}" height="{dh}" rx="10" class="card"/>')
    body.append(
        f'<text x="{dx + 24}" y="{dy + 26}" font-size="11" font-weight="700" letter-spacing="1" class="muted">PEER REVIEW</text>'
        + "".join(
            f'<rect x="{lx}" y="{dy + 17}" width="10" height="10" rx="2" style="fill: var(--{lv})"/>'
            f'<text x="{lx + 15}" y="{dy + 26}" font-size="11" class="muted">{lv}</text>'
            for lx, lv in [(dx + dw - 150, "lexical"), (dx + dw - 82, "sentence")]
        )
    )
    lex_order = sorted(
        {tag for line in K["lines"] for _, tag in line if tag.startswith("L")}, key=lambda t: -int(t[1:])
    )
    t_lex = {tag: 2.4 + 1.0 * k for k, tag in enumerate(lex_order)}  # in reading order
    t_sen = 2.4 + 1.0 * len(lex_order) + 0.4
    lit = {
        tag: tl.add(
            [
                (0, "fill: var(--text)"),
                (t, "fill: var(--text)"),
                (t + 0.4, f"fill: var({'--lexical' if tag != 'S' else '--sentence'})"),
                (T - 0.6, f"fill: var({'--lexical' if tag != 'S' else '--sentence'})"),
                (T - 0.25, "fill: var(--text)"),
                (T, "fill: var(--text)"),
            ]
        )
        for tag, t in {**t_lex, "S": t_sen}.items()
    }
    for i, line in enumerate(K["lines"]):
        y = dy + 58 + 21 * i
        if not line:
            continue
        show = tl.show(0.2 + 0.1 * i, fade=0.3)
        if any(tag == "S" for _, tag in line):
            bar = tl.show(t_sen, off="opacity: 0", on="opacity: 1", fade=0.3)
            body.append(
                f'<rect x="{dx + 12}" y="{y - 13}" width="4" height="18" rx="2" class="{bar}" style="fill: var(--sentence)"/>'
            )
        spans = []
        for text, tag in line:
            if not tag:
                spans.append(f"<tspan>{esc(text)}</tspan>")
            elif tag == "S":
                spans.append(f'<tspan class="{lit["S"]}" style="fill: var(--sentence)">{esc(text)}</tspan>')
            else:
                spans.append(
                    f'<tspan class="{lit[tag]}" font-weight="700" text-decoration="underline" '
                    f'style="fill: var(--lexical)">{esc(text)}</tspan>'
                )
        weight = ' font-weight="700"' if i == 0 else ""
        body.append(
            f'<text x="{dx + 24}" y="{y}" font-size="13.5" class="serif {show}"{weight} xml:space="preserve">{"".join(spans)}</text>'
        )
    # matches panel
    px, pw = 610, 366
    body.append(
        f'<text x="{px}" y="{dy + 12}" font-size="11" font-weight="700" letter-spacing="1" class="muted">MODEL / HUMAN</text>'
    )
    for k, m in enumerate(K["lexical"]):
        y = dy + 24 + 74 * k
        a = tl.show(
            t_lex[f"L{k}"], off="opacity: 0; transform: translateX(14px)", on="opacity: 1; transform: translateX(0px)"
        )
        body.append(
            f'<g class="{a}"><rect x="{px}" y="{y}" width="{pw}" height="66" rx="10" class="card"/>'
            f'<rect x="{px}" y="{y}" width="5" height="66" rx="2" style="fill: var(--lexical)"/>'
            f'<text x="{px + 18}" y="{y + 25}" font-size="15" font-weight="700" class="serif" font-style="italic">“{esc(m["pattern"])}”</text>'
            f'<text x="{px + pw - 16}" y="{y + 29}" font-size="24" font-weight="700" text-anchor="end" style="fill: var(--lexical)">{m["lift"]}×</text>'
            f'<text x="{px + 18}" y="{y + 51}" font-size="12" class="muted">Model <tspan font-weight="700" style="fill: var(--text)">{m["model"]}</tspan>'
            f'   ·   Human <tspan font-weight="700" style="fill: var(--text)">{m["human"]}</tspan></text></g>'
        )
    y = dy + 24 + 74 * len(K["lexical"])
    a = tl.show(t_sen, off="opacity: 0; transform: translateX(14px)", on="opacity: 1; transform: translateX(0px)")
    sent = "".join(
        f'<text x="{px + 18}" y="{y + 44 + 18 * j}" font-size="12.5" class="serif" font-style="italic">{esc(s)}</text>'
        for j, s in enumerate(K["sentence"])
    )
    body.append(
        f'<g class="{a}"><rect x="{px}" y="{y}" width="{pw}" height="{dy + dh - y}" rx="10" class="card"/>'
        f'<rect x="{px}" y="{y}" width="5" height="{dy + dh - y}" rx="2" style="fill: var(--sentence)"/>'
        f'<text x="{px + 18}" y="{y + 22}" font-size="11" font-weight="700" letter-spacing="1" style="fill: var(--sentence)">SENTENCE PATTERNS</text>'
        f"{sent}</g>"
    )
    return svg(
        W,
        H,
        "SlopBank highlights overused patterns in a document (paper Figure 16): in a GPT-6 Astra peer review, the lexical "
        "patterns 'moderately confident', 'materially' and 'central empirical' and two sentence patterns, the "
        "recommendation and confidence lines, are matched against the Peer Review bank.",
        tl.css(),
        "\n".join(body),
    )


def main() -> None:
    figures = [
        ("overview", overview),
        ("patterns", patterns),
        ("ranks", ranks),
        ("slopbench", slopbench),
        ("slopbank", slopbank),
    ]
    from site_figures import FIGURES

    figures += FIGURES
    for name, make in figures:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{name}.svg").write_text(make(), encoding="utf-8")
        print(f"wrote assets/figures/{name}.svg")


if __name__ == "__main__":
    main()
