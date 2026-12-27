"""Reflow the original 12/26 SVG layers without redrawing glyphs, axes or data."""

import xml.etree.ElementTree as ET
from copy import deepcopy

SVG = "{http://www.w3.org/2000/svg}"

MOTION = """
@media screen and (prefers-reduced-motion: no-preference) {
  @keyframes draw { from { stroke-dashoffset: 1 } to { stroke-dashoffset: 0 } }
  @keyframes focus { 40% { stroke: #c2185b; stroke-width: 2 } }
  @keyframes ink { from { opacity: .35 } }
  @keyframes mark { 0% { opacity: .35 } 45% { fill: #f1bcd1 } }
  .draw { stroke-dasharray: 1; animation: draw 450ms ease-in-out var(--delay) backwards }
  .focus path:last-child { animation: focus 800ms ease-in-out var(--delay) backwards }
  .ink { animation: ink 480ms ease-in-out var(--delay) backwards }
  .mark path { animation: mark 700ms ease-in-out var(--delay) backwards }
}
#still:target ~ * * { animation: none !important }
"""


def canvas(width, height, title, x=0, y=0):
    panel = ET.Element(
        SVG + "svg",
        {
            "width": str(width),
            "height": str(height),
            "viewBox": f"{x} {y} {width} {height}",
        },
    )
    ET.SubElement(panel, SVG + "title").text = title
    ET.SubElement(panel, SVG + "style", id="still").text = MOTION
    ET.SubElement(
        panel,
        SVG + "rect",
        x=str(x),
        y=str(y),
        width=str(width),
        height=str(height),
        fill="white",
    )
    return panel


def place(panel, nodes, transform=""):
    group = ET.SubElement(panel, SVG + "g")
    if transform:
        group.set("transform", transform)
    group.extend(deepcopy(nodes))
    return group


def animate(node, effect, delay):
    node.set("class", effect)
    node.set("style", f"--delay:{delay}ms")
    if effect == "draw":
        node.set("pathLength", "1")


def context(svg, mobile):
    # Source order is backgrounds, reader icons, arrows, then title and body glyphs.
    title = "The same reader encounters a sentence pattern once and then 1,128 times"
    groups = [
        svg[2:4] + svg[54:56] + svg[139:141] + svg[157:243],
        svg[4:10] + svg[141:146] + svg[243:469],
        [svg[10]] + svg[58:60] + svg[146:157] + svg[469:535],
    ]
    if mobile:
        panel = canvas(376, 636, title)
        for nodes, x, y in zip(groups, (148.32, 454.32, 785.88), (12, 220, 419)):
            place(panel, nodes, f"translate(197 {y}) scale(1.2) translate(-{x} -55)")
        # Both transitions now span the same vertical gap.
        arrows = [
            place(
                panel,
                [svg[56]],
                f"translate(30 {y}) rotate(90) translate(-273 -142.56)",
            )[0]
            for y in (178, 390)
        ]
    else:
        panel = canvas(882, 180, title, 22, 48)
        for nodes in groups:
            place(panel, nodes)
        arrows = place(panel, svg[56:58])
    for arrow, delay in zip(arrows, (410, 1350)):
        animate(arrow[0], "draw", delay)
    for layer, delay in zip((2, 4, 6, 8), (100, 660, 850, 1040)):
        animate(
            panel.find(f'.//{{*}}g[@clip-path="url(#clip_{layer})"]'), "mark", delay
        )
    animate(panel.find('.//{*}g[@clip-path="url(#clip_9)"]'), "focus", 1550)
    return panel


def method(svg, mobile):
    title = "SlopDetector compares model and human responses in five steps"
    panel = canvas(376, 498, title) if mobile else canvas(882, 165, title, 22, 256)
    # Reunite each framed drawing with its original numeral and heading.
    # In this export those labels are separate from the internal text and artwork.
    groups = [
        svg[16:23] + svg[65:75] + svg[552:565] + svg[654:690],
        svg[75:82] + svg[565:579] + svg[690:716],
        svg[23:30] + svg[82:85] + svg[579:600] + svg[716:756],
        svg[30:54] + svg[600:623] + svg[756:793],
        [svg[85]] + svg[623:654] + svg[793:824],
    ]
    offsets = [
        (-18.16, -260),
        (14.72, -260),
        (-329.92, -94),
        (-318.64, -94),
        (-615.16, 74),
    ]
    for i, (nodes, (x, y)) in enumerate(zip(groups, offsets)):
        step = place(
            panel,
            [svg[11 + i], svg[60 + i]] + nodes,
            f"translate({x} {y})" if mobile else "",
        )
        animate(step[0], "focus", 475 * i)
        if i == 3:
            for j, cell in enumerate(step[2:26]):
                animate(cell, "ink", 1350 + 60 * (j % 6))
    # Only adjacent boxes in the same row share an arrow.
    for i, arrow in enumerate(svg[86:90]):
        if mobile and i % 2:
            continue
        transform = (
            ("translate(-1 -260)" if i == 0 else "translate(-324 -94)")
            if mobile
            else ""
        )
        animate(place(panel, [arrow], transform)[0][0], "draw", 275 + 475 * i)
    return panel


def evolution(svg):
    # Each row of the portrait plot becomes a separate landscape figure. All
    # three inherit the original column headings and measurement units.
    assert len(svg) == 827
    assert (
        "".join(n.get("data-text") for n in svg[664:688]) == "LexicalSentenceParagraph"
    )
    rows = (
        # name, title, height, graph, heading, legend, original graph top, legend top
        ("a", "Thinking", 142, svg[2:212], svg[688:700], svg[765:789], 45.36, 31.88),
        (
            "b",
            "Agent harnesses",
            92,
            svg[212:331],
            svg[700:724],
            svg[789:806],
            184.32,
            166.52,
        ),
        (
            "c",
            "Post-training",
            160,
            svg[331:664],
            svg[724:754],
            svg[806:827],
            264.96,
            251.48,
        ),
    )
    for name, title, height, graph, heading, legend, top, key in rows:
        panel = canvas(284.4, height, title + " and model–human AMW")
        place(panel, heading, f"translate(0 {20 - key:.2f})")
        place(panel, legend, f"translate(0 {5 - key:.2f})")
        place(panel, svg[664:688], "translate(0 12)")
        place(panel, svg[754:765], f"translate(0 {height - 390})")
        data = place(panel, graph, f"translate(0 {32 - top:.2f})")
        # Animate only the connectors between paired observations.
        for line in data.findall('./{*}g/{*}path[@stroke-width="1.1"]'):
            animate(line, "draw", 150)
        yield f"evolution-{name}", panel


def framework(svg):
    assert len(svg) == 824
    for mobile, suffix in ((False, ""), (True, "-mobile")):
        yield "context" + suffix, context(svg, mobile)
        yield "method" + suffix, method(svg, mobile)
