"""The site's figures for the paper's results (paper v5: Figures 1 right, 3, 5, 6, 7, 8).

Data: paper_figures_v5.json, extracted from the paper's figures and tables (values decoded from the vector
drawing where the paper prints none; see each entry's "source"). Helpers and theme come from make_figures.
"""

from __future__ import annotations

import ast
import json
import math

from make_figures import HERE, Timeline, esc, header, svg, text_width

PAPER = {e["key"]: e for e in json.loads((HERE / "paper_figures_v5.json").read_text(encoding="utf-8"))}
LEVELS = ("lexical", "sentence", "paragraph")
LEVEL_NAME = {"lexical": "Lexical", "sentence": "Sentence", "paragraph": "Paragraph"}

# Categorical colors that read on both the light and the dark background.
FAMILY_COLOR = {
    "Qwen": "#3b82f6",
    "Llama": "#f97316",
    "OLMo": "#14b8a6",
    "Gemma": "#ec4899",
    "GPT": "#22c55e",
    "Claude": "#d97706",
    "DeepSeek": "#6366f1",
    "GLM": "#84cc16",
    "Kimi": "#06b6d4",
    "MiniMax": "#eab308",
    "Other": "#94a3b8",
}
FAMILY_ORDER = ["Qwen", "Llama", "OLMo", "Gemma", "GPT", "Claude", "DeepSeek", "GLM", "Kimi", "MiniMax", "Other"]


def family(name: str) -> str:
    n = name.lower()
    for key, fam in (
        ("qwen", "Qwen"),
        ("llama", "Llama"),
        ("olmo", "OLMo"),
        ("gemma", "Gemma"),
        ("gpt", "GPT"),
        ("claude", "Claude"),
        ("opus", "Claude"),
        ("deepseek", "DeepSeek"),
        ("glm", "GLM"),
        ("kimi", "Kimi"),
        ("minimax", "MiniMax"),
    ):
        if key in n:
            return fam
    return "Other"


def lit(x):
    """Some extracted fields are Python literals stored as strings."""
    return ast.literal_eval(x) if isinstance(x, str) else x


def strip_id(label: str) -> str:
    """'30 Qwen 3 8B' -> 'Qwen 3 8B' (the paper's trees number their leaves)."""
    head, _, rest = label.partition(" ")
    return rest if head.isdigit() or head == "H" else label


def polyline_length(pts: list[tuple[float, float]]) -> float:
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def draw_line(tl: Timeline, pts, start: float, dur: float, style: str, width: float = 2.2) -> str:
    """A polyline drawn from its first point to its last (pixel dash lengths, so no pathLength artifacts)."""
    n = polyline_length(pts) + 2
    cls = tl.grow(start, dur, prop="stroke-dashoffset", a=f"{n:.1f}", b="0")
    d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return (
        f'<polyline points="{d}" class="{cls}" fill="none" '
        f'style="{style}; stroke-width: {width}; stroke-dasharray: {n:.1f}; stroke-linejoin: round; stroke-linecap: round"/>'
    )


def static_only(tl: Timeline) -> str:
    """Hidden while animating; shown in the static frame (reduced motion, non-animating renderers)."""
    return tl.add([(0, "opacity: 0"), (tl.period, "opacity: 0")])


def nice_max(v: float, steps: int = 4) -> tuple[float, float]:
    """A round axis maximum >= v and its tick step."""
    raw = v / steps
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if m * mag >= raw:
            return m * mag * steps, m * mag
    return v, raw


def legend(items: list[tuple[str, str]], x: float, y: float, size: float = 12, gap: float = 18) -> list[str]:
    out = []
    for name, color in items:
        out.append(
            f'<circle cx="{x + 5}" cy="{y - 4}" r="5" style="fill: {color}"/>'
            f'<text x="{x + 15}" y="{y}" font-size="{size}">{esc(name)}</text>'
        )
        x += 15 + text_width(name, size) + gap
    return out


# ---- Figure 1 (right): how many Slop patterns at each ratio threshold -----------------------------------------
def threshold() -> str:
    W, H, T = 1000, 425, 11.0
    tl = Timeline(T, "t")
    e = PAPER["threshold"]
    panels = [p for p in e["panels"] if p["name"].startswith("(right)")]
    colors = ["#3b82f6", "#ef4444", "#d97706", "#22c55e", "#8b5cf6"]
    names = [s["name"] for s in panels[0]["series"]]
    means = {"Lexical": "13,947.8", "Sentence": "390.8", "Paragraph": "58.0"}
    body = [
        header(
            "How many Slop patterns does a model have?",
            "All ten domains: patterns whose model/human frequency ratio is at least x, for five models.",
        )
    ]
    pw, ph, top, left0 = 270, 220, 108, 70
    for i, p in enumerate(panels):
        lv = p["name"].split()[-1]
        x0 = left0 + i * (pw + 50)
        ymax, _ = nice_max(max(y for s in p["series"] for _, y in s["points"]))

        def fx(v, x0=x0):
            return x0 + (math.log10(v) - 1) / (math.log10(2000) - 1) * pw

        def fy(v, ymax=ymax):
            return top + ph - v / ymax * ph

        body.append(
            f'<text x="{x0}" y="{top - 14}" font-size="13" font-weight="700" style="fill: var(--{lv.lower()})">{lv}</text>'
        )
        for k in range(5):
            v = ymax * k / 4
            body.append(
                f'<line x1="{x0}" y1="{fy(v):.1f}" x2="{x0 + pw}" y2="{fy(v):.1f}" style="stroke: var(--faint)"/>'
                f'<text x="{x0 - 6}" y="{fy(v) + 4:.1f}" font-size="10.5" text-anchor="end" class="muted">{v:,.0f}</text>'
            )
        for v in (10, 30, 100, 300, 1000):
            body.append(
                f'<text x="{fx(v):.1f}" y="{top + ph + 16}" font-size="10.5" text-anchor="middle" class="muted">{v:,}×</text>'
            )
        # the x = 100 marker with the mean count the paper reports
        mk = tl.show(4.6 + 0.3 * i)
        body.append(
            f'<g class="{mk}"><line x1="{fx(100):.1f}" y1="{top}" x2="{fx(100):.1f}" y2="{top + ph}" '
            f'style="stroke: var(--muted); stroke-dasharray: 3 3"/>'
            f'<text x="{fx(100) + 5:.1f}" y="{top + 12}" font-size="11" class="muted">mean at 100×: {means[lv]}</text></g>'
        )
        for j, s in enumerate(p["series"]):
            pts = [(fx(x), fy(y)) for x, y in s["points"] if x <= 2000]
            body.append(draw_line(tl, pts, 0.4 + 0.25 * j, 3.2, f"stroke: {colors[j]}", 2))
    body.append(
        f'<text x="{W / 2}" y="{top + ph + 40}" font-size="12" text-anchor="middle" class="muted">'
        "x: model/human frequency ratio threshold (log scale) · y: number of Slop patterns with a ratio of at least x</text>"
    )
    leg = tl.show(0.2)
    body.append(f'<g class="{leg}">' + "".join(legend(list(zip(names, colors)), 230, H - 20)) + "</g>")
    return svg(
        W,
        H,
        "Number of Slop patterns with a model/human frequency ratio of at least x, for GLM-5, Kimi K3, Claude Opus "
        "5.5, GPT-6 Astra and DeepSeek V4 Pro across ten domains. At x = 100 the five models average 13,947.8 "
        "lexical, 390.8 sentence and 58.0 paragraph patterns.",
        tl.css(),
        "\n".join(body),
    )


# ---- Figure 3: family trees -------------------------------------------------------------------------------
def trees() -> str:
    W, H, T = 1000, 900, 14.0
    tl = Timeline(T, "r")
    panel = next(p for p in PAPER["trees"]["panels"] if p["name"] == "(d) Overall")
    tree = lit(panel["tree_nested"])
    cx, cy, R = 500, 482, 240

    leaves: list[str] = []

    def collect(n):
        if isinstance(n, list):
            for c in n:
                collect(c)
        else:
            leaves.append(n)

    collect(tree)
    n_leaf = len(leaves)
    angle = {leaf: -math.pi / 2 + 2 * math.pi * (i + 0.5) / n_leaf for i, leaf in enumerate(leaves)}

    def depth_of(n):
        return 0 if not isinstance(n, list) else 1 + max(depth_of(c) for c in n)

    max_d = depth_of(tree)

    def pos(a, r):
        return cx + r * math.cos(a), cy + r * math.sin(a)

    edges: list[tuple[int, str]] = []  # (depth, svg)

    def layout(n, d):
        """Returns the node's angle; leaves sit on the outer circle, internal nodes at radius ~ depth."""
        r = R * d / max_d
        if not isinstance(n, list):
            return angle[n], R
        kids = [layout(c, d + 1) for c in n]
        a_lo, a_hi = min(k[0] for k in kids), max(k[0] for k in kids)
        for a, rr in kids:
            x1, y1 = pos(a, r)
            x2, y2 = pos(a, rr)
            edges.append((d, f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"/>'))
        if r > 0 and a_hi > a_lo:
            xa, ya = pos(a_lo, r)
            xb, yb = pos(a_hi, r)
            large = 1 if a_hi - a_lo > math.pi else 0
            edges.append((d, f'<path d="M{xa:.1f},{ya:.1f} A{r:.1f},{r:.1f} 0 {large} 1 {xb:.1f},{yb:.1f}" fill="none"/>'))
        return (a_lo + a_hi) / 2, r

    layout(tree, 0)
    body = [
        header(
            "Models cluster by family; Human sits with older open models",
            "Neighbor-joining tree of 62 models and Human from Overall distances, all three levels combined.",
        )
    ]
    for d in range(max_d + 1):
        group = [s for dd, s in edges if dd == d]
        if group:
            c = tl.show(0.3 + 2.4 * d / max_d)
            body.append(f'<g class="{c}" style="stroke: var(--muted); stroke-width: 1.1">' + "".join(group) + "</g>")
    lab = tl.show(2.9)
    labels = []
    for leaf in leaves:
        a = angle[leaf]
        name = strip_id(leaf)
        is_h = name == "Human"
        col = "#cf222e" if is_h else FAMILY_COLOR[family(name)]
        x, y = pos(a, R)
        tx, ty = pos(a, R + 10)
        deg = math.degrees(a)
        flip = 90 < (deg % 360) < 270
        rot = deg + 180 if flip else deg
        anchor = "end" if flip else "start"
        labels.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{5 if is_h else 3.6}" style="fill: {col}"/>'
            f'<text x="{tx:.1f}" y="{ty:.1f}" font-size="{11 if is_h else 9.5}" text-anchor="{anchor}" '
            f'dominant-baseline="middle" transform="rotate({rot:.1f} {tx:.1f} {ty:.1f})"'
            f'{" font-weight=\"700\"" if is_h else ""}>{esc(name)}</text>'
        )
    body.append(f'<g class="{lab}">' + "".join(labels) + "</g>")

    # Highlight three groups in turn: Gemma 4, Qwen 3, Human's smallest group.
    groups = lit(panel["family_groups"])
    human_split = [x for x in lit(panel["smallest_split_with_Human"])]
    spots = [
        (lit(groups["Gemma 4 (6)"])["smallest_split"], "The six Gemma 4 models form their own group in all four trees", "#ec4899"),
        (lit(next(v for k, v in groups.items() if k.startswith("Qwen 3")))["smallest_split"],
         "So do Qwen 3 4B, 8B, 14B and 32B", "#3b82f6"),
        (human_split, "Human groups with Llama, OLMo 2 and Qwen 2.5 models", "#cf222e"),
    ]
    for k, (members, caption, color) in enumerate(spots):
        t0 = 4.0 + 3.1 * k
        c = tl.show(t0, t0 + 2.8)
        angs = sorted(angle[m] for m in members if m in angle)
        if not angs:
            continue
        a_lo, a_hi = angs[0], angs[-1]
        r_arc = R - 14
        xa, ya = pos(a_lo, r_arc)
        xb, yb = pos(a_hi, r_arc)
        large = 1 if a_hi - a_lo > math.pi else 0
        body.append(
            f'<g class="{c}" style="opacity: 0"><path d="M{xa:.1f},{ya:.1f} A{r_arc},{r_arc} 0 {large} 1 {xb:.1f},{yb:.1f}" '
            f'fill="none" style="stroke: {color}; stroke-width: 16; stroke-linecap: round; stroke-opacity: 0.35"/>'
            f'<text x="{W / 2}" y="{H - 22}" font-size="15" font-weight="600" text-anchor="middle">{esc(caption)}</text></g>'
        )
    body.append(
        f'<text x="{W / 2}" y="{H - 22}" font-size="14" font-weight="600" text-anchor="middle" class="{static_only(tl)}">'
        "Gemma 4 and Qwen 3 models form their own groups; Human groups with Llama, OLMo 2 and Qwen 2.5</text>"
    )
    fams = [f for f in FAMILY_ORDER if any(family(strip_id(x)) == f for x in leaves)]
    leg = tl.show(0.2)
    body.append(
        f'<g class="{leg}">'
        + "".join(legend([(f, FAMILY_COLOR[f]) for f in fams] + [("Human", "#cf222e")], 30, 90, 11.5, 12))
        + "</g>"
    )
    return svg(
        W,
        H,
        "Radial neighbor-joining tree of 62 models and Human built from Overall distances. The six Gemma 4 models "
        "form one group, as do Qwen 3 4B, 8B, 14B and 32B; Human's smallest group contains Llama, OLMo 2 and Qwen "
        "2.5 models.",
        tl.css(),
        "\n".join(body),
    )


# ---- Figure 5: which models write alike -------------------------------------------------------------------
def similarity() -> str:
    W, H, T = 1000, 500, 12.0
    tl = Timeline(T, "s")
    p = PAPER["similarity"]["panels"][0]
    cols, rows = lit(p["columns"]), lit(p["rows"])
    body = [
        header(
            "Which models write alike?",
            "Rank of each candidate by Overall distance to seven reference models in Creative Writing (1 = closest).",
        )
    ]
    x0, y0, cw, ch = 140, 200, 38, 30
    css_bins = (
        ":root { --b1: #245f73; --b2: #6da0ad; --b3: #d3e6ec; --b4: #f2f4f7; --t1: #ffffff; --t4: #59636e; }\n"
        "  @media (prefers-color-scheme: dark) { :root { --b1: #5fb3c9; --b2: #2f6b7a; --b3: #1d3a43; --b4: #161b22;"
        " --t1: #0d1117; --t4: #9198a1; } }"
    )

    def fill(r):
        if r is None:
            return "var(--faint)", "var(--muted)"
        if r == 1:
            return "var(--b1)", "var(--t1)"
        if r <= 3:
            return "var(--b2)", "var(--text)"
        if r <= 10:
            return "var(--b3)", "var(--text)"
        return "var(--b4)", "var(--t4)"

    for j, c in enumerate(cols):
        x = x0 + j * cw + cw / 2
        body.append(
            f'<text x="{x - 4:.1f}" y="{y0 - 8}" font-size="11" transform="rotate(-60 {x - 4:.1f} {y0 - 8})">{esc(c)}</text>'
        )
    for i, row in enumerate(rows):
        y = y0 + i * ch
        c = tl.show(0.3 + 0.35 * i)
        cells = [f'<text x="{x0 - 10}" y="{y + 20}" font-size="12.5" font-weight="600" text-anchor="end">{esc(row["reference"])}</text>']
        for j, r in enumerate(row["ranks"]):
            bg, fg = fill(r)
            x = x0 + j * cw
            cells.append(
                f'<rect x="{x + 1}" y="{y + 1}" width="{cw - 2}" height="{ch - 2}" rx="3" style="fill: {bg}"/>'
                f'<text x="{x + cw / 2:.1f}" y="{y + 19.5}" font-size="11" text-anchor="middle" style="fill: {fg}">'
                f'{"–" if r is None else r}</text>'
            )
        body.append(f'<g class="{c}">' + "".join(cells) + "</g>")
    # Callouts: Claude Opus 5's closest three are from other families; GPT-6 Astra's closest two are GPT models.
    ref_i = {r["reference"]: i for i, r in enumerate(rows)}
    col_j = {c: j for j, c in enumerate(cols)}
    spots = [
        ("Claude Opus 5", ["Kimi K3", "GLM 5.3", "GLM-5.3 Flash"], "Claude Opus 5's three closest models are Kimi K3, GLM 5.3 and GLM-5.3 Flash"),
        ("GPT-6 Astra", ["GPT-5.6 Sol", "GPT-5.3 Codex"], "GPT-6 Astra's two closest models are GPT models"),
    ]
    for k, (ref, targets, caption) in enumerate(spots):
        t0 = 3.0 + 3.6 * k
        c = tl.show(t0, t0 + 3.2)
        i = ref_i[ref]
        boxes = "".join(
            f'<rect x="{x0 + col_j[t] * cw - 1}" y="{y0 + i * ch - 1}" width="{cw + 2}" height="{ch + 2}" rx="4" '
            f'fill="none" style="stroke: #cf222e; stroke-width: 2.5"/>'
            for t in targets
        )
        body.append(
            f'<g class="{c}" style="opacity: 0">{boxes}<text x="{W / 2}" y="{y0 + len(rows) * ch + 34}" font-size="14" '
            f'font-weight="600" text-anchor="middle">{esc(caption)}</text></g>'
        )
    body.append(
        f'<text x="{W / 2}" y="{y0 + len(rows) * ch + 34}" font-size="14" font-weight="600" text-anchor="middle" '
        f'class="{static_only(tl)}">Close matches cross families (Claude Opus 5 → Kimi K3, GLM 5.3, GLM-5.3 Flash)</text>'
    )
    keys = [("1", "var(--b1)"), ("2–3", "var(--b2)"), ("4–10", "var(--b3)"), ("11+", "var(--b4)")]
    lx = 150
    leg = []
    for label, color in keys:
        leg.append(
            f'<rect x="{lx}" y="{H - 30}" width="16" height="12" rx="2" style="fill: {color}; stroke: var(--line)"/>'
            f'<text x="{lx + 22}" y="{H - 20}" font-size="11.5">{label}</text>'
        )
        lx += 70
    body.append("".join(leg) + f'<text x="{lx + 10}" y="{H - 20}" font-size="11.5" class="muted">rank among 72 candidates</text>')
    return svg(
        W,
        H,
        "Ranks of 20 candidate models by Overall distance to seven reference models in Creative Writing. Claude "
        "Opus 5's three closest models are Kimi K3, GLM 5.3 and GLM-5.3 Flash; GPT-6 Astra's two closest are "
        "GPT-5.6 Sol and GPT-5.3 Codex.",
        css_bins + "\n  " + tl.css(),
        "\n".join(body),
    )


# ---- Figure 6(d): cross-domain spread relative to Human -----------------------------------------------------------
def spread() -> str:
    W, H, T = 1000, 400, 10.0
    tl = Timeline(T, "d")
    p = PAPER["spread"]["panels"][0]
    rows, means = p["rows"], p["means"]
    body = [
        header(
            "Humans adapt to the domain; models keep their habits",
            "Each model's mean distance between its own ten domains, divided by Human's.",
        )
    ]
    x0, x1 = 160, 940
    lo, hi = 1, 40

    def fx(v):
        return x0 + (math.log10(max(v, lo)) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * (x1 - x0)

    for v in (1, 2, 5, 10, 20, 40):
        body.append(
            f'<line x1="{fx(v):.1f}" y1="92" x2="{fx(v):.1f}" y2="{H - 62}" style="stroke: var(--faint)"/>'
            f'<text x="{fx(v):.1f}" y="{H - 44}" font-size="11" text-anchor="middle" class="muted">{v}×</text>'
        )
    body.append(
        f'<line x1="{fx(1):.1f}" y1="92" x2="{fx(1):.1f}" y2="{H - 62}" style="stroke: #cf222e; stroke-width: 2"/>'
        f'<text x="{fx(1) + 6:.1f}" y="104" font-size="12" font-weight="700" style="fill: #cf222e">Human = 1×</text>'
    )
    for i, lv in enumerate(LEVELS):
        yc = 150 + i * 80
        body.append(
            f'<text x="{x0 - 16}" y="{yc + 4}" font-size="14" font-weight="700" text-anchor="end" '
            f'style="fill: var(--{lv})">{LEVEL_NAME[lv]}</text>'
        )
        for k, r in enumerate(rows):
            v = r[f"{lv}_ratio"]
            jitter = ((k * 37) % 23 - 11) * 2.0
            dx = fx(v) - fx(1)
            slide = tl.add(
                [
                    (0, f"transform: translateX({-dx:.1f}px); opacity: 0"),
                    (0.4 + 0.6 * i, f"transform: translateX({-dx:.1f}px); opacity: 0"),
                    (0.55 + 0.6 * i, f"transform: translateX({-dx:.1f}px); opacity: 1"),
                    (1.6 + 0.6 * i + 0.01 * k, "transform: translateX(0px); opacity: 1"),
                    (T - 0.6, "transform: translateX(0px); opacity: 1"),
                    (T - 0.25, f"transform: translateX({-dx:.1f}px); opacity: 0"),
                    (T, f"transform: translateX({-dx:.1f}px); opacity: 0"),
                ]
            )
            body.append(
                f'<circle cx="{fx(v):.1f}" cy="{yc + jitter:.1f}" r="4" class="{slide}" '
                f'style="fill: {FAMILY_COLOR[family(r["model"])]}; fill-opacity: 0.8"/>'
            )
        m = means[lv]
        pop = tl.show(3.4 + 0.4 * i, off="opacity: 0; transform: scale(0.3)", on="opacity: 1; transform: scale(1)")
        xm = fx(m)
        body.append(
            f'<g class="{pop} pop"><path d="M{xm:.1f},{yc - 13} l11,13 l-11,13 l-11,-13 z" '
            f'style="fill: var(--text); stroke: var(--bg); stroke-width: 2"/>'
            f'<text x="{xm + 16:.1f}" y="{yc - 12}" font-size="15" font-weight="800" '
            f'style="paint-order: stroke; stroke: var(--bg); stroke-width: 4">{m}×</text></g>'
        )
    body.append(
        f'<text x="{W / 2}" y="{H - 18}" font-size="12" text-anchor="middle" class="muted">'
        f"dots: the {len(rows)} models whose values the paper lists, colored by family · diamonds: average over "
        f"all {p['means_models']} models · log scale</text>"
    )
    return svg(
        W,
        H,
        f"Mean cross-domain distance of models divided by Human's. Averaged over {p['means_models']} models it is "
        f"{means['lexical']} times at the lexical level, {means['sentence']} times at the sentence level and "
        f"{means['paragraph']} times at the paragraph level; dots show the {len(rows)} models whose values the paper "
        "lists.",
        tl.css(),
        "\n".join(body),
    )


# ---- Figure 8: style instructions -----------------------------------------------------------------
STYLE_COLOR = {"ODP": "#3b82f6", "Humanizer": "#d97706", "StopSlop": "#22c55e"}


def deslop_patterns() -> str:
    W, H, T = 1000, 430, 11.0
    tl = Timeline(T, "q")
    body = [
        header(
            "Style instructions remove layout habits and add word habits",
            "Slop patterns no longer selected (left) and newly selected (right) after adding each instruction, "
            "Creative Writing.",
        )
    ]
    panels = PAPER["deslop_patterns"]["panels"]
    pw, top, rh = 300, 128, 36
    for i, p in enumerate(panels):
        lv = LEVELS[i]
        x0 = 30 + i * (pw + 25)
        mid = x0 + 150 if i == 0 else x0 + 120
        mx = max(max(r["no_longer_selected"], r["newly_selected"]) for r in p["rows"])
        scale_l = (mid - x0 - 64) / mx if i else (mid - x0 - 10) / mx
        scale_r = (x0 + pw - mid - 54) / mx
        body.append(
            f'<text x="{x0}" y="{top - 26}" font-size="14" font-weight="700" style="fill: var(--{lv})">{LEVEL_NAME[lv]}</text>'
            f'<line x1="{mid}" y1="{top - 12}" x2="{mid}" y2="{top + 6 * rh}" style="stroke: var(--muted)"/>'
        )
        for k, r in enumerate(p["rows"]):
            y = top + k * rh
            model, style = [s.strip() for s in r["row"].split("·")]
            if i == 0:
                body.append(
                    f'<text x="{x0}" y="{y + 17}" font-size="11.5"><tspan font-weight="600">{model}</tspan> '
                    f'<tspan style="fill: {STYLE_COLOR[style]}">{style}</tspan></text>'
                )
            lw, rw = r["no_longer_selected"] * scale_l, r["newly_selected"] * scale_r
            g1 = tl.grow(0.5 + 0.12 * k + 0.5 * i, 1.0, a="scaleX(0)", b="scaleX(1)")
            g2 = tl.grow(1.2 + 0.12 * k + 0.5 * i, 1.0)
            body.append(
                f'<rect x="{mid - lw:.1f}" y="{y + 5}" width="{lw:.1f}" height="18" rx="2" class="{g1}" '
                f'style="fill: var(--human); transform-box: fill-box; transform-origin: right center"/>'
                f'<rect x="{mid}" y="{y + 5}" width="{max(rw, 1):.1f}" height="18" rx="2" class="{g2} grow" style="fill: var(--{lv})"/>'
            )
            net = r["net_change_pct"]
            lab = tl.show(2.6 + 0.5 * i)
            col = "#cf222e" if net > 0 else "#1a7f37"
            body.append(
                f'<text x="{x0 + pw - 2}" y="{y + 18}" font-size="12" font-weight="700" text-anchor="end" '
                f'class="{lab}" style="fill: {col}">{net:+.1f}%</text>'
            )
        body.append(
            f'<text x="{mid - 6}" y="{top + 6 * rh + 18}" font-size="10.5" text-anchor="end" class="muted">← dropped</text>'
            f'<text x="{mid + 6}" y="{top + 6 * rh + 18}" font-size="10.5" class="muted">added →</text>'
        )
    cap = tl.show(4.2)
    body.append(
        f'<text x="{W / 2}" y="{H - 22}" font-size="14" font-weight="600" text-anchor="middle" class="{cap}">'
        "All six model–instruction pairs end with fewer paragraph patterns and more lexical patterns</text>"
    )
    return svg(
        W,
        H,
        "Slop patterns dropped and added after style instructions (ODP, Humanizer, StopSlop) for GPT-5.6 Sol and "
        "Claude Opus 5. Paragraph pattern counts fall in all six pairs (up to 93.8%), lexical counts rise in all six "
        "(up to 155.7%).",
        tl.css(),
        "\n".join(body),
    )


def deslop_distance() -> str:
    W, H, T = 1000, 400, 11.0
    tl = Timeline(T, "w")
    body = [
        header(
            "Do style instructions move models closer to Human?",
            "AMW distance to Human before (dot) and after (arrow tip) each instruction, Creative Writing.",
        )
    ]
    panels = PAPER["deslop_distance"]["panels"]
    pw, top, rh = 270, 124, 34
    for i, p in enumerate(panels):
        lv = LEVELS[i]
        x0 = 168 + i * (pw + 12)
        vals = [v[0] for s in p["series"] for v in s["points"].values()]
        lo, hi = 0, max(vals) * 1.08

        def fx(v, x0=x0, hi=hi):
            return x0 + 10 + v / hi * (pw - 20)

        body.append(
            f'<text x="{x0 + 10}" y="{top - 22}" font-size="14" font-weight="700" style="fill: var(--{lv})">{LEVEL_NAME[lv]}</text>'
            f'<line x1="{x0 + 10}" y1="{top + 6 * rh + 2}" x2="{x0 + pw - 10}" y2="{top + 6 * rh + 2}" style="stroke: var(--line)"/>'
            f'<text x="{x0 + 10}" y="{top + 6 * rh + 18}" font-size="10.5" class="muted">0</text>'
            f'<text x="{x0 + pw - 10}" y="{top + 6 * rh + 18}" font-size="10.5" text-anchor="end" class="muted">'
            f"{hi:.0f} ×10⁻³</text>"
        )
        k = 0
        for s in p["series"]:
            model = s["name"]
            o = s["points"]["Original"][0]
            for style in ("ODP", "Humanizer", "StopSlop"):
                v = s["points"][style][0]
                y = top + k * rh + 16
                if i == 0:
                    body.append(
                        f'<text x="{x0 - 4}" y="{y + 4}" font-size="11.5" text-anchor="end"><tspan font-weight="600">'
                        f'{"GPT-5.6 Sol" if "GPT" in model else "Claude Opus 5"}</tspan> '
                        f'<tspan style="fill: {STYLE_COLOR[style]}">{style}</tspan></text>'
                    )
                better = v < o
                col = "#1a7f37" if better else "#cf222e"
                n = abs(fx(v) - fx(o))
                dash = tl.grow(0.6 + 0.15 * k + 0.6 * i, 1.1, prop="stroke-dashoffset", a=f"{n:.1f}", b="0")
                body.append(
                    f'<circle cx="{fx(o):.1f}" cy="{y}" r="4.5" style="fill: var(--muted)"/>'
                    f'<line x1="{fx(o):.1f}" y1="{y}" x2="{fx(v):.1f}" y2="{y}" class="{dash}" '
                    f'style="stroke: {col}; stroke-width: 3; stroke-dasharray: {n:.1f}; stroke-linecap: round"/>'
                )
                tip = tl.show(1.7 + 0.15 * k + 0.6 * i)
                d = 1 if v > o else -1
                body.append(
                    f'<path class="{tip}" d="M{fx(v) + 5 * d:.1f},{y} l{-9 * d},-6 l0,12 z" style="fill: {col}"/>'
                )
                k += 1
    cap = tl.show(4.4)
    body.append(
        f'<text x="{W / 2}" y="{H - 22}" font-size="14" font-weight="600" text-anchor="middle" class="{cap}">'
        "Distances fall in all six pairs at the paragraph level, in five at the sentence level, in two at the lexical level</text>"
    )
    return svg(
        W,
        H,
        "AMW distance to Human before and after three style instructions for GPT-5.6 Sol and Claude Opus 5 in "
        "Creative Writing. Paragraph distances fall in all six pairs, sentence distances in five, lexical in two.",
        tl.css(),
        "\n".join(body),
    )


# ---- Figure 7: thinking, harnesses, post-training ------------------------------------------------------------
EVOLUTION = [
    (
        "Thinking makes final answers less human-like",
        "Creative Writing: AMW distance to Human without and with thinking; each column has its own scale.",
        "non_thinking", "thinking", "non-thinking → thinking", 0,
        "In Creative Writing, all seven thinking configurations of Qwen 3.5 and Gemma 4 are farther from Human than "
        "their non-thinking versions at all three levels.",
    ),
    (
        "Agent harnesses bring answers closer to human writing",
        "Ten domains: AMW distance to Human for a direct API call and the same model inside an agent harness.",
        "direct", "harness", "direct API → agent harness", 1,
        "Across ten domains, Claude Sonnet 5.5 in Claude Code, GPT-6.1 Sol in Codex CLI and GLM-5.3 in ZCode are "
        "closer to Human in sentence and paragraph patterns than the same models called directly.",
    ),
    (
        "Post-training moves models away from human writing",
        "Ten domains: AMW distance to Human for a base model and its post-trained versions.",
        "base", "post_training", "base → post-trained", 2,
        "Across ten domains, all nine post-trained models are farther from Human than their base models at all three "
        "levels, most of all in paragraph layout.",
    ),
]


def evolution_part(k: int) -> str:
    title, sub, a_key, b_key, legend_txt, idx, alt = EVOLUTION[k]
    rows = PAPER["evolution"]["panels"][idx]["rows"]
    T = 9.0
    tl = Timeline(T, f"e{k}")
    rh, top = 26, 128
    W = 1000
    H = top + len(rows) * rh + 64
    body = [header(title, sub)]
    x_label, cw, c0 = 215, 245, 250
    for j, lv in enumerate(LEVELS):
        body.append(
            f'<text x="{c0 + j * cw + (cw - 60) / 2:.0f}" y="{top - 22}" font-size="14" font-weight="700" '
            f'text-anchor="middle" style="fill: var(--{lv})">{LEVEL_NAME[lv]}</text>'
        )
    for j, lv in enumerate(LEVELS):
        vals = [r[lv][key] for r in rows for key in (a_key, b_key)]
        lo, hi = min(vals), max(vals)
        span = hi - lo or 1
        lo, hi = lo - 0.08 * span, hi + 0.08 * span
        for i, r in enumerate(rows):
            yy = top + i * rh + 10
            a, b = r[lv][a_key], r[lv][b_key]
            xa = c0 + j * cw + (a - lo) / (hi - lo) * (cw - 60)
            xb = c0 + j * cw + (b - lo) / (hi - lo) * (cw - 60)
            col = "#cf222e" if b > a else "#1a7f37"
            n = abs(xb - xa)
            st = 0.9 + 0.12 * i + 0.25 * j
            dash = tl.grow(st, 0.9, prop="stroke-dashoffset", a=f"{n:.1f}", b="0")
            dot = tl.show(0.3 + 0.05 * i)
            end = tl.show(st + 0.85)
            body.append(
                f'<circle class="{dot}" cx="{xa:.1f}" cy="{yy}" r="4.5" style="fill: var(--bg); stroke: var(--muted); stroke-width: 1.6"/>'
                f'<line class="{dash}" x1="{xa:.1f}" y1="{yy}" x2="{xb:.1f}" y2="{yy}" '
                f'style="stroke: {col}; stroke-width: 2.6; stroke-dasharray: {n:.1f}"/>'
                f'<circle class="{end}" cx="{xb:.1f}" cy="{yy}" r="5" style="fill: {col}"/>'
            )
            if j == 2:
                lab = tl.show(st + 1.0)
                body.append(
                    f'<text class="{lab}" x="{W - 18}" y="{yy + 4}" font-size="11" text-anchor="end" '
                    f'style="fill: {col}">{r[lv]["change_pct"]:+.0f}%</text>'
                )
    for i, r in enumerate(rows):
        body.append(f'<text x="{x_label}" y="{top + i * rh + 14}" font-size="12.5" text-anchor="end">{esc(r["pair"])}</text>')
    body.append(
        f'<text x="{W / 2}" y="{H - 18}" font-size="11.5" text-anchor="middle" class="muted">'
        f"open dot → filled dot: {esc(legend_txt)} · red: farther from Human · green: closer · "
        "right column: paragraph change</text>"
    )
    return svg(W, H, alt, tl.css(), "\n".join(body))


def evolution_thinking() -> str:
    return evolution_part(0)


def evolution_harness() -> str:
    return evolution_part(1)


def evolution_posttraining() -> str:
    return evolution_part(2)


# ---- Figure 6(a)–(c), Table 142: which domains are most distinctive -------------------------------------------------------------
def domains() -> str:
    W, T = 1000, 9.0
    tl = Timeline(T, "m")
    rows = PAPER["domains"]["panels"][0]["rows"]
    rows = sorted(rows, key=lambda r: -r["model_mean_x1e-3"])
    top, rh = 120, 34
    H = top + len(rows) * rh + 56
    body = [
        header(
            "Each domain has its own patterns, for models more than for people",
            "Mean All-level AMW distance between a domain and the other nine, averaged over 68 models, and for Human.",
        )
    ]
    x0, x1 = 190, 900
    hi = max(r["model_mean_x1e-3"] for r in rows) * 1.08

    def fx(v):
        return x0 + v / hi * (x1 - x0)

    for v in range(0, int(hi) + 1):
        body.append(
            f'<line x1="{fx(v):.1f}" y1="{top - 8}" x2="{fx(v):.1f}" y2="{top + len(rows) * rh}" style="stroke: var(--faint)"/>'
            f'<text x="{fx(v):.1f}" y="{top + len(rows) * rh + 16}" font-size="11" text-anchor="middle" class="muted">{v}</text>'
        )
    for i, r in enumerate(rows):
        y = top + i * rh
        m, h = r["model_mean_x1e-3"], r["human_x1e-3"]
        g1 = tl.grow(0.4 + 0.12 * i, 1.0)
        g2 = tl.grow(1.4 + 0.12 * i, 0.6)
        lab = tl.show(1.6 + 0.12 * i)
        body.append(
            f'<text x="{x0 - 12}" y="{y + 15}" font-size="13" text-anchor="end">{esc(r["domain"])}</text>'
            f'<rect x="{x0}" y="{y + 2}" width="{fx(m) - x0:.1f}" height="14" rx="3" class="{g1} grow" style="fill: var(--sentence)"/>'
            f'<rect x="{x0}" y="{y + 19}" width="{max(fx(h) - x0, 2):.1f}" height="8" rx="2" class="{g2} grow" style="fill: #cf222e"/>'
            f'<text class="{lab}" x="{fx(m) + 8:.1f}" y="{y + 14}" font-size="11.5" font-weight="600">{m:.2f}</text>'
            f'<text class="{lab}" x="{max(fx(h), x0 + 2) + 8:.1f}" y="{y + 28}" font-size="10.5" style="fill: #cf222e">{h:.2f}</text>'
        )
    body.append(
        f'<text x="{W / 2}" y="{H - 16}" font-size="11.5" text-anchor="middle" class="muted">'
        "blue: model average · red: Human · AMW ×10⁻³, all three levels combined</text>"
    )
    return svg(
        W,
        H,
        "Mean cross-domain distance of each domain, averaged over 68 models and for Human. Student Essay, Creative "
        "Writing and Peer Review are the most distinctive domains for models; Peer Review is the most distinctive for "
        "Human, and Human's values are far smaller in every domain.",
        tl.css(),
        "\n".join(body),
    )


FIGURES = [
    ("threshold", threshold),
    ("trees", trees),
    ("similarity", similarity),
    ("spread", spread),
    ("deslop_patterns", deslop_patterns),
    ("deslop_distance", deslop_distance),
    ("domains", domains),
    ("evolution_thinking", evolution_thinking),
    ("evolution_harness", evolution_harness),
    ("evolution_posttraining", evolution_posttraining),
]
