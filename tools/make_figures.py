"""Extract method steps, family trees and chart inputs from the 12/26 paper SVG export."""

import argparse
import json
import re
import xml.etree.ElementTree as ET
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile

ASSETS = Path(__file__).resolve().parents[1] / "assets"
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def group(svg, n):
    layer = svg.find(f'.//{{*}}g[@clip-path="url(#clip_{n})"]')
    if layer is None:
        raise ValueError(f"Missing layer {n}. Check the paper export.")
    return layer


def xy(node):
    matrix = node.get("transform").removeprefix("matrix(").removesuffix(")")
    return tuple(map(float, matrix.split(",")[-2:]))


def numbers(path):
    return list(map(float, re.findall(r"-?[\d.]+", path.get("d"))))


def copy_defs(svg, panel):
    refs = set(re.findall(r"#([\w-]+)", ET.tostring(panel, encoding="unicode")))
    defs = ET.Element(f"{{{NS}}}defs")
    for item in svg[0]:
        if item.get("id") in refs:
            defs.append(deepcopy(item))
    panel.insert(0, defs)


def method(svg):
    """Keep the original graphics, vector cells, formula and every label inside each box."""
    folder = ASSETS / "method"
    folder.mkdir(exist_ok=True)
    # Frame boundaries and interior clip layers of the five steps.
    steps = [
        ("prompts", 33.84, 186.48, [*range(15, 22), *range(64, 74)]),
        ("levels", 211.68, 326.88, range(74, 81)),
        ("extraction", 352.08, 491.76, [*range(22, 29), *range(81, 84)]),
        ("vectors", 516.96, 688.32, range(29, 53)),
        ("distance", 713.52, 892.8, [84]),
    ]
    glyphs = [g for g in svg.findall("{*}use") if xy(g)[1] >= 295]
    assigned = 0
    scenes = []
    for i, (name, start, end, layers) in enumerate(steps):
        width = end - start + 4
        view = f"{start - 2:.2f} 293.2 {width:.2f} 122.8"
        step = ET.Element(f"{{{NS}}}svg", {"viewBox": view})
        step.append(deepcopy(group(svg, 10 + i)))
        for layer in layers:
            step.append(deepcopy(group(svg, layer)))
        for glyph in glyphs:
            if start <= xy(glyph)[0] <= end:
                step.append(deepcopy(glyph))
                assigned += 1
        copy_defs(svg, step)
        ET.ElementTree(step).write(folder / f"{name}.svg", encoding="utf-8")

        # The large animated drawing uses the same vectors without the small
        # frame. Keep each glyph with the object it labels as the scene builds.
        step.remove(step[1])
        for n, part in enumerate(step.findall("{*}g")):
            if name == "prompts":
                t = [
                    0,
                    680,
                    805,
                    930,
                    740,
                    865,
                    990,
                    225,
                    325,
                    420,
                    420,
                    1190,
                    1310,
                    1430,
                    1250,
                    1370,
                    1490,
                ][n]
            elif name == "levels":
                t = [650, 770, 890, 1290, 1410, 1530, 1650][n]
            elif name == "extraction":
                t = [250, 375, 500, 625, 750, 875, 1450, 920, 1070, 1220][n]
            elif name == "vectors":
                t = 80 + n * 65 + (200 if n >= 18 else 0)
            else:
                t = 790
            stroke = (
                name == "levels"
                or name == "distance"
                or (name == "prompts" and n >= 7)
                or (name == "extraction" and n >= 7)
            )
            part.set("class", "ink" if stroke else "tile")
            part.set("style", f"--t:{t}ms")
        for glyph in step.findall("{*}use"):
            x, y = xy(glyph)
            if name == "prompts":
                t = (95 if 100 < x < 120 else 0) if y < 330 else 1080
            elif name == "levels":
                t = 50 if y < 340 else 620 if y < 370 else 1260
            elif name == "extraction":
                t = 1830 if y > 390 else 1570 if x > 432 else 0
            elif name == "vectors":
                t = 1850 if y > 390 else 1350 if y > 370 else 0
            else:
                t = 1300 if y > 370 else int(6 * (x - 750))
            glyph.set("style", f"--t:{t}ms")
        step.set("aria-hidden", "true")
        # On narrow screens the five drawings share one document. Keep
        # glyph and clip-path IDs local to their step even in that layout.
        markup = ET.tostring(step, encoding="unicode")
        scenes.append(re.sub(r'(id="|href="#|url\(#)', rf"\g<1>{name}-", markup))
    assert assigned == len(glyphs) == 170
    return scenes


def tree_panel(panel, names):
    # The dotted leaders run from the marker to the edge of its label. Match
    # on side and baseline instead of assuming the same order in all four trees.
    left, bottom = xy(panel[0])
    _, _, width, height, _ = numbers(panel[0])
    labels = {}
    for glyph in panel.findall("{*}use"):
        if glyph.get("transform").startswith("matrix(6.8,"):
            x, y = xy(glyph)
            key = (x - left > 150, round(bottom - y, 2))
            labels.setdefault(key, []).append(glyph.get("data-text"))
    leaves = []
    assert len(labels) == len(panel[1]) == 63
    for guide in panel[1]:
        coords = numbers(guide)
        if "V" in guide.get("d"):
            coords.insert(2, coords[0])
        assert len(coords) == 6
        side = coords[-2] > 150
        key = min(
            (k for k in labels if k[0] == side), key=lambda k: abs(k[1] - coords[-1])
        )
        assert abs((coords[-1] - key[1]) - 1.8) < 0.2
        code, label = "".join(labels.pop(key)).split(maxsplit=1)
        idx = 0 if code == "H" else int(code)
        assert label == (names.setdefault(idx, label) if idx else "Human")
        leaves.append([idx, *[round(v, 3) for v in coords]])
    assert not labels and sorted(l[0] for l in leaves) == list(range(63))
    paths = panel.findall('.//{*}path[@stroke="#3e4c59"]')
    assert len(paths) == 183
    return {
        "width": width,
        "height": height,
        "leaves": leaves,
        "branches": [p.get("d") for p in paths],
    }


def trees(svg):
    (ASSETS / "trees").mkdir(exist_ok=True)
    names = {}
    panels = []
    for name, index in zip(
        ["lexical", "sentence", "paragraph", "overall"], [5, 77, 149, 221]
    ):
        panel = group(svg, index)
        panels.append(tree_panel(panel, names))
        x, bottom = xy(panel[0])
        _, _, width, height, _ = numbers(panel[0])
        view = f"{x} {bottom - height} {width} {height}"
        tree = ET.Element(
            f"{{{NS}}}svg",
            {
                "viewBox": view,
                "width": "1320",
                "height": str(round(1320 * height / width)),
            },
        )
        # Standalone images retain the whole tree. The site draws its branch
        # strokes in the foreground, in the same coordinate system as the labels.
        ET.SubElement(tree, f"{{{NS}}}style", {"id": "live"}).text = """
@media screen {
  #live:target ~ g path[stroke="#3e4c59"] { visibility: hidden }
}"""
        tree.append(deepcopy(panel))
        copy_defs(svg, tree)
        ET.ElementTree(tree).write(ASSETS / "trees" / f"{name}.svg", encoding="utf-8")
    return {"names": names, "panels": panels}


def similarities(svg):
    # Cell labels use a different type size from the row/column labels.
    rows = {}
    for glyph in svg.findall("{*}use"):
        if glyph.get("transform").startswith("matrix(6.85,"):
            x, y = xy(glyph)
            rows.setdefault(round(y, 1), []).append((x, glyph.get("data-text")))
    scores = []
    for y in sorted(rows):
        line = "".join(c for _, c in sorted(rows[y]))
        scores.append(
            [None if n == "—" else float(n) for n in re.findall(r"—|0\.\d\d", line)]
        )
    assert len(scores) == 12 and all(len(row) == 19 for row in scores)
    assert all(row[i % 6] is None for i, row in enumerate(scores))
    # Outlines use *unrounded* similarities. Read the marked cells directly.
    outlined = []
    for path in svg.findall('.//{*}path[@stroke="#8d2536"]'):
        x, y = numbers(path)[:2]
        r = round((233.33 - y) / 11.7) if y > 140 else 6 + round((111.4 - y) / 11.7)
        outlined.append([r, 6 + round((x - 201.47) / 20.4)])
    assert len(outlined) == 12
    return {"scores": scores, "outlined": outlined}


def benchmarks(svg):
    # Both axes are integer ranks. Sort by Slop rank and recover the other
    # permutation, then verify all five correlations against the printed values.
    panels = []
    for layer, expected in zip(
        (3, 22, 40, 54, 65), (0.571, 0.535, 0.336, -0.417, -0.394)
    ):
        points = sorted(xy(marker[0]) for marker in group(svg, layer))
        ys = sorted((y for _, y in points), reverse=True)
        ranks = [1 + ys.index(y) for _, y in points]
        n = len(ranks)
        rho = 1 - 6 * sum((i - r) ** 2 for i, r in enumerate(ranks, 1)) / (
            n * (n**2 - 1)
        )
        assert round(rho, 3) == expected
        panels.append({"ranks": ranks, "rho": expected})
    return panels


def domains(svg):
    # Preserve the original log-scale swarm coordinates, including the vertical
    # jitter. These are plot positions, not precise measurements for named models.
    swarm = [[], [], []]
    for point in svg.findall('.//{*}path[@fill="#9ba4ad"]'):
        if not point.get("d").startswith("M0"):
            continue
        x, y = xy(point)
        level = round((y - 55.74) / 34.08)
        swarm[level].append(
            [
                round((x - 342.108) / 115.128, 5),
                round((y - 55.74 - level * 34.08) / 34.08, 5),
            ]
        )
    assert all(len(row) == 68 for row in swarm)
    for row, shown in zip(swarm, (9.8, 13.9, 9.5), strict=True):
        # The geometric axis runs from 1 to 30. Check the arithmetic means.
        assert round(sum(30**x for x, _ in row) / len(row), 1) == shown
    pairs = []
    for layer, origin in zip((6, 31, 56), (62.244, 152.1, 241.956)):
        rows = []
        for path in group(svg, layer):
            human, _, mean = numbers(path)
            rows.append([round((x - origin) / 74.88, 5) for x in (human, mean)])
        assert len(rows) == 10
        pairs.append(rows)
    # The numeric labels beside the filled points, in domain order.
    means = [
        [1.121, 1.031, 0.612, 0.600, 0.597, 0.565, 0.564, 0.509, 0.490, 0.474],
        [3.843, 1.281, 1.958, 2.716, 2.083, 1.971, 1.461, 1.636, 1.476, 1.332],
        [1.405, 1.233, 0.810, 0.772, 0.829, 0.736, 1.391, 0.704, 0.742, 0.746],
    ]
    for row, labels, limit in zip(pairs, means, (1.5, 5, 2)):
        assert all(
            abs(end * limit - label) < 0.00052 for (_, end), label in zip(row, labels)
        )
    return {"swarm": swarm, "pairs": pairs, "means": means}


def evolution(svg):
    # Each horizontal path goes from the baseline to the paired configuration.
    # Keep its direction and normalize within its own panel, not across levels.
    panels = []
    for columns, size in [((6, 31, 56), 7), ((80, 92, 104), 3), ((119, 152, 185), 9)]:
        rows = []
        for i in range(size):
            row = []
            for start, origin in zip(columns, (110.88, 171.36, 231.84)):
                before, _, after = numbers(group(svg, start + i)[0])
                row.append([round((x - origin) / 48.24, 6) for x in (before, after)])
            rows.append(row)
        panels.append(rows)
    assert all(a < b for i in (0, 2) for row in panels[i] for a, b in row)
    marks = [
        numbers(p)[0]
        for p in svg.findall('.//{*}path[@stroke="#52606d"]')
        if "V" in p.get("d")
    ]
    assert len(marks) == 27
    labels = [
        [[0.15, 0.2, 0.25], [0.3, 0.5, 0.7], [0.6, 1.2, 1.8]],
        [[0.2, 0.24, 0.28], [0.4, 0.6, 0.8], [6, 9, 12]],
        [[0.1, 0.5, 0.9], [0.4, 1.2, 2], [0, 7, 14]],
    ]
    ticks = []
    for i, columns in enumerate(labels):
        ticks.append([])
        for j, values in enumerate(columns):
            origin = [110.88, 171.36, 231.84][j]
            start = 9 * i + 3 * j
            ticks[i].append(
                [
                    [round((x - origin) / 48.24, 6), label]
                    for x, label in zip(marks[start : start + 3], values)
                ]
            )
    return {"pairs": panels, "ticks": ticks}


def paper_panels(number, svg):
    """Write standalone drawings for the project page from the paper export."""
    import panels

    folder = ASSETS / "paper"
    folder.mkdir(exist_ok=True)
    export = {2: panels.framework, 8: panels.evolution}
    for name, panel in export[number](svg):
        copy_defs(svg, panel)
        ET.indent(panel)
        ET.ElementTree(panel).write(folder / f"{name}.svg", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument(
        "--paper", type=Path, help="12/26 PDF for model–human comparisons and ranks"
    )
    args = parser.parse_args()
    loaders = {
        2: method,
        4: trees,
        5: similarities,
        6: benchmarks,
        7: domains,
        8: evolution,
    }
    overviews = {
        4: "families",
        5: "similarity",
        6: "benchmarks",
        7: "domains",
        8: "evolution",
        9: "deslopping",
    }
    folder = ASSETS / "comparisons"
    folder.mkdir(exist_ok=True)
    plots = {}
    with ZipFile(args.archive) as archive:
        for n, title in overviews.items():
            (name,) = [f for f in archive.namelist() if f.startswith(f"Figure_{n:02}_")]
            (folder / f"{title}.svg").write_bytes(archive.read(name))
        for n, load in loaders.items():
            (name,) = [f for f in archive.namelist() if f.startswith(f"Figure_{n:02}_")]
            svg = ET.fromstring(archive.read(name))
            if n in (2, 8):
                paper_panels(n, svg)
            data = load(svg)
            if data is not None:
                plots[load.__name__] = data
    if args.paper:
        from appendix import appendix

        paper = appendix(
            args.paper, plots["trees"]["names"], plots["similarities"]["scores"]
        )
        (ASSETS / "appendix.js").write_text(
            "// Generated from the paper appendix. Distances are estimates from plotted points.\n"
            + "const appendix = "
            + json.dumps(paper)
            + ";\n"
        )
    (ASSETS / "method.js").write_text(
        "// Generated inline drawings from the paper's method diagram.\nconst scenes = "
        + json.dumps(plots.pop("method"))
        + ";\n"
    )
    (ASSETS / "plots.js").write_text(
        "// Generated by tools/make_figures.py from the paper SVGs.\nconst plots = "
        + json.dumps(plots)
        + ";\n"
    )


if __name__ == "__main__":
    main()
