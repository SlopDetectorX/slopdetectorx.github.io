"""Read the 12/26 manuscript's Creative Writing ranks and distances to Human.

All model IDs are checked against the four labeled trees. Distances are
interpolated from vector point centers, so the UI must mark them as estimates.
"""

import math
import re
from itertools import pairwise
from pathlib import Path
from statistics import correlation


def creative_writing_ranks(page, scores):
    # Each reference group has six columns within and thirteen outside the family.
    lines = page.get_text().splitlines()
    cells = [
        int(s) if s != "—" else None
        for s in lines[
            lines.index("GPT-6 Astra") : lines.index(
                "Figure 15: Overall ranks in Creative Writing. Each reference model (row) ranks the other 72 models."
            )
        ]
        if re.fullmatch("—|[0-9]{1,2}", s)
    ]
    assert len(cells) == 12 * 19
    rows = []
    for start in (0, 114):
        for j in range(6):
            a, b = start + j * 6, start + 36 + j * 13
            row = cells[a : a + 6] + cells[b : b + 13]
            assert row[j] is None and len(set(row)) == 19
            ordered = sorted(
                (rank, s)
                for rank, s in zip(row, scores[len(rows)], strict=True)
                if rank is not None
            )
            assert all(a[1] >= b[1] for a, b in pairwise(ordered))
            rows.append(row)
    return rows


def ranks(values):
    order = sorted(values)
    return [order.index(v) + (order.count(v) - 1) / 2 for v in values]


def read_panel(page, names):
    # Dot, connector, numeric label and key share export order. Check the
    # connector endpoints too, since the nearest number is often a different model.
    lines = page.get_text().splitlines()
    key = [line.split(maxsplit=1) for line in lines if re.match(r"^\d\d  \S", line)]
    assert [(int(i), s) for i, s in key] == sorted(names.items())
    draws = page.get_drawings()
    dots = [d for d in draws if d["type"] == "fs" and d["items"][0][0] == "c"]
    leaders = [
        d["items"][0][1:]
        for d in draws
        if d["type"] == "s"
        and d["items"][0][0] == "l"
        and max(d["rect"].width, d["rect"].height) < 25
    ]
    labels = [
        d["rect"] for d in draws if d["type"] == "f" and abs(d["rect"].width - 6) < 0.1
    ]
    assert len(dots) == len(leaders) == len(labels) == len(names) == 62

    # Verify the text in each corresponding label box, including rotated PDF text.
    words = [w for w in page.get_text("words") if re.fullmatch(r"\d\d", w[4])]
    for i, box in enumerate(labels, 1):
        assert any(
            w[4] == f"{i:02}"
            and (box.x0 < (w[0] + w[2]) / 2 < box.x1)
            and (box.y0 < (w[1] + w[3]) / 2 < box.y1)
            for w in words
        ), i

    ticks = [d["rect"] for d in draws if d["type"] == "fs" and d["items"][0][0] == "l"]

    def axis(vertical):
        coords = [
            t.y0 if vertical else t.x0 for t in ticks if (t.height == 0) == vertical
        ]
        tick_labels = [
            w
            for w in page.get_text("words")
            if re.fullmatch(r"\d\.\d{1,2}", w[4])
            and (
                w[2] < min(r.x0 for r in ticks) + 1
                if vertical
                else abs(w[1] - max(r.y0 for r in ticks) - 3) < 2
            )
        ]
        values = [
            float(w[4])
            for w in sorted(tick_labels, key=lambda w: -w[1] if vertical else w[0])
        ]
        assert len(values) == len(coords) >= 4, (values, coords)

        def interpolate(x):
            return values[0] + (values[-1] - values[0]) * (x - coords[0]) / (
                coords[-1] - coords[0]
            )

        assert all(abs(interpolate(x) - v) < 0.00001 for x, v in zip(coords, values))
        return interpolate

    amw, mmd = axis(False), axis(True)
    values = []
    for dot, (a, b), box in zip(dots, leaders, labels, strict=True):
        center = (dot["rect"].tl + dot["rect"].br) * 0.5
        assert 1.45 < abs(center - a) < 1.5
        assert abs((box.tl + box.br) * 0.5 - b) < 5
        values.append([amw(center.x), mmd(center.y)])
    return values


def appendix(pdf: Path, names, scores):
    import pymupdf

    with pymupdf.open(pdf) as doc:
        order = creative_writing_ranks(doc[27], scores)
        panels = []
        for i, (rho, closest) in enumerate(
            zip([0.986, 0.957, 0.876, 0.855], [(37, 37), (12, 12), (17, 17), (12, 17)])
        ):
            estimates = read_panel(doc[30 + i], names)
            xs, ys = [ranks(v) for v in zip(*estimates)]
            assert (xs.index(0) + 1, ys.index(0) + 1) == closest
            assert math.isclose(round(correlation(xs, ys), 3), rho)
            panels.append([[round(x, 4), round(y, 4)] for x, y in estimates])
    return {"ranks": order, "estimates": panels}
