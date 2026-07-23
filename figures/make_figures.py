#!/usr/bin/env python3
"""Generate the exact BBF counterexample figures using only the Python stdlib.

The quotient is reconstructed from its three defining rules; no edge list is
hand-drawn.  Assertions below check every count, degree, parity-matching edge,
and the three weight-transport identities before any SVG is written.
"""

from __future__ import annotations

from collections import Counter
from itertools import combinations
from math import hypot
from pathlib import Path
from xml.sax.saxutils import escape


HERE = Path(__file__).resolve().parent
OMEGA = range(4)


def even_permutation(values: tuple[int, ...]) -> bool:
    return sum(
        values[i] > values[j]
        for i in range(len(values))
        for j in range(i + 1, len(values))
    ) % 2 == 0


def edge(u: str, v: str) -> tuple[str, str]:
    return tuple(sorted((u, v)))


POINTS = tuple(f"a{i}" for i in OMEGA)
ARCS = tuple(f"b{i}{j}" for i in OMEGA for j in OMEGA if i != j)
VERTICES = POINTS + ARCS

INCIDENCE = {
    edge(f"a{i}", f"b{i}{j}")
    for i in OMEGA
    for j in OMEGA
    if i != j
} | {
    edge(f"a{j}", f"b{i}{j}")
    for i in OMEGA
    for j in OMEGA
    if i != j
}

TAIL_TRIANGLES = {
    edge(f"b{i}{j}", f"b{i}{k}")
    for i in OMEGA
    for j, k in combinations((x for x in OMEGA if x != i), 2)
}

PARITY_MATCHING: set[tuple[str, str]] = set()
for i in OMEGA:
    for j in OMEGA:
        if i == j:
            continue
        remaining = [x for x in OMEGA if x not in (i, j)]
        k, l = remaining
        if not even_permutation((i, j, k, l)):
            k, l = l, k
        PARITY_MATCHING.add(edge(f"b{i}{j}", f"b{k}{l}"))

ALL_EDGES = INCIDENCE | TAIL_TRIANGLES | PARITY_MATCHING

assert len(VERTICES) == 16
assert len(INCIDENCE) == 24
assert len(TAIL_TRIANGLES) == 12
assert len(PARITY_MATCHING) == 6
assert len(ALL_EDGES) == 42
assert not (INCIDENCE & TAIL_TRIANGLES)
assert not (INCIDENCE & PARITY_MATCHING)
assert not (TAIL_TRIANGLES & PARITY_MATCHING)

degrees = Counter(v for uv in ALL_EDGES for v in uv)
assert all(degrees[f"a{i}"] == 6 for i in OMEGA)
assert all(degrees[f"b{i}{j}"] == 5 for i in OMEGA for j in OMEGA if i != j)
assert PARITY_MATCHING == {
    edge("b01", "b23"),
    edge("b02", "b31"),
    edge("b03", "b12"),
    edge("b10", "b32"),
    edge("b13", "b20"),
    edge("b21", "b30"),
}


def compose(p: tuple[int, ...], q: tuple[int, ...]) -> tuple[int, ...]:
    """Return p o q (apply q first, then p)."""
    return tuple(p[q[i]] for i in OMEGA)


def transport(weights: tuple[int, ...], p: tuple[int, ...]) -> tuple[int, ...]:
    """Transport weights by p: the weight at i moves to p(i)."""
    out = [0] * 4
    for i, value in enumerate(weights):
        out[p[i]] = value
    return tuple(out)


tau = (1, 0, 2, 3)
x_const = (0, 1, 2, 3)  # the coefficients after removing the common t
y_const = transport(x_const, tau)
H: dict[int, tuple[int, ...]] = {}
for k in (1, 2, 3):
    s = list(range(4))
    s[k - 1], s[k] = s[k], s[k - 1]
    h = compose(tau, tuple(s))
    gx = list(x_const)
    gx[k] -= 1
    hy = list(y_const)
    hy[tau[k]] -= 1
    assert even_permutation(h)
    assert transport(tuple(gx), h) == tuple(hy)
    H[k] = h

assert H == {
    1: (0, 1, 2, 3),
    2: (1, 2, 0, 3),
    3: (1, 0, 3, 2),
}


FONT = "Inter, Avenir Next, Helvetica Neue, Arial, sans-serif"
MONO = "SFMono-Regular, Menlo, Consolas, monospace"
INK = "#172033"
MUTED = "#5B657A"
PAPER = "#F8FAFC"
WHITE = "#FFFFFF"
POINT_BLUE = "#1F5AA6"
POINT_PALE = "#DCEBFF"
ARC_INK = "#155E63"
ARC_PALE = "#DDF7F4"
INC_BLUE = "#72A7DF"
TAIL_TEAL = "#0F8A83"
MATCH_MAGENTA = "#B73578"
MATCH_PALE = "#FBE4F0"
GREEN = "#138A62"
GREEN_PALE = "#DDF5EA"
RED = "#C43D4B"
RED_PALE = "#FCE7E9"
GOLD = "#D38A19"
GOLD_PALE = "#FFF1CC"
BORDER = "#D7DEE9"


def attrs(**values: object) -> str:
    parts = []
    for key, value in values.items():
        key = key.rstrip("_").replace("_", "-")
        parts.append(f'{key}="{escape(str(value))}"')
    return " ".join(parts)


class SVG:
    def __init__(self, width: int, height: int, view_width: int, view_height: int,
                 title: str, description: str):
        self.lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {view_width} {view_height}" role="img" aria-labelledby="title desc">',
            f"  <title id=\"title\">{escape(title)}</title>",
            f"  <desc id=\"desc\">{escape(description)}</desc>",
            "  <defs>",
            "    <filter id=\"shadow\" x=\"-20%\" y=\"-20%\" width=\"140%\" height=\"140%\">",
            "      <feDropShadow dx=\"0\" dy=\"3\" stdDeviation=\"5\" flood-color=\"#24324A\" flood-opacity=\"0.12\"/>",
            "    </filter>",
            f"    <marker id=\"arrow-green\" markerWidth=\"9\" markerHeight=\"9\" refX=\"7.5\" refY=\"4.5\" orient=\"auto\"><path d=\"M0,0 L9,4.5 L0,9 Z\" fill=\"{GREEN}\"/></marker>",
            f"    <marker id=\"arrow-muted\" markerWidth=\"9\" markerHeight=\"9\" refX=\"7.5\" refY=\"4.5\" orient=\"auto\"><path d=\"M0,0 L9,4.5 L0,9 Z\" fill=\"{MUTED}\"/></marker>",
            "  </defs>",
        ]

    def add(self, raw: str) -> None:
        self.lines.append("  " + raw)

    def rect(self, x: float, y: float, w: float, h: float, *, r: float = 0,
             fill: str = "none", stroke: str = "none", sw: float = 0, **extra: object) -> None:
        self.add(f"<rect {attrs(x=x, y=y, width=w, height=h, rx=r, fill=fill, stroke=stroke, stroke_width=sw, **extra)}/>")

    def circle(self, x: float, y: float, r: float, *, fill: str = "none",
               stroke: str = "none", sw: float = 0, **extra: object) -> None:
        self.add(f"<circle {attrs(cx=x, cy=y, r=r, fill=fill, stroke=stroke, stroke_width=sw, **extra)}/>")

    def line(self, x1: float, y1: float, x2: float, y2: float, *,
             stroke: str = INK, sw: float = 2, **extra: object) -> None:
        self.add(f"<line {attrs(x1=x1, y1=y1, x2=x2, y2=y2, stroke=stroke, stroke_width=sw, **extra)}/>")

    def path(self, d: str, *, stroke: str = INK, sw: float = 2,
             fill: str = "none", **extra: object) -> None:
        self.add(f"<path {attrs(d=d, stroke=stroke, stroke_width=sw, fill=fill, **extra)}/>")

    def text(self, x: float, y: float, value: str, *, size: float = 24,
             fill: str = INK, weight: int | str = 400, anchor: str = "start",
             family: str = FONT, style: str = "normal", **extra: object) -> None:
        text_attrs = attrs(
            x=x, y=y, fill=fill, font_family=family, font_size=size,
            font_weight=weight, font_style=style, text_anchor=anchor, **extra,
        )
        self.add(f"<text {text_attrs}>{escape(value)}</text>")

    def group_start(self, **extra: object) -> None:
        self.add(f"<g {attrs(**extra)}>")

    def group_end(self) -> None:
        self.add("</g>")

    def write(self, path: Path) -> None:
        path.write_text("\n".join(self.lines + ["</svg>", ""]), encoding="utf-8")


def pretty_vertex(v: str) -> str:
    subs = str.maketrans("0123", "₀₁₂₃")
    return v[0] + v[1:].translate(subs)


def build_quotient_figure(path: Path) -> None:
    svg = SVG(
        3600, 2400, 1800, 1200,
        "The exact 16-vertex A4 quotient",
        "A labeled graph with four point vertices, twelve oriented-arc vertices, "
        "24 point-arc incidence edges, 12 tail-triangle edges, and 6 parity-matching edges.",
    )
    svg.rect(0, 0, 1800, 1200, fill=PAPER)
    svg.text(64, 72, "The 16-vertex oriented-arc quotient Q", size=43, weight=750)
    svg.text(66, 112, "All 42 edges are shown; color records the defining rule.", size=22, fill=MUTED)

    point_pos = {0: (340.0, 330.0), 1: (970.0, 330.0), 2: (340.0, 880.0), 3: (970.0, 880.0)}
    arc_pos: dict[tuple[int, int], tuple[float, float]] = {}
    for i in OMEGA:
        for j in OMEGA:
            if i == j:
                continue
            x, y = point_pos[i]
            xx, yy = point_pos[j]
            dx, dy = xx - x, yy - y
            length = hypot(dx, dy)
            # The same local left offset for both orientations separates b_ij and b_ji.
            arc_pos[i, j] = (
                x + 0.22 * dx - 32 * dy / length,
                y + 0.22 * dy + 32 * dx / length,
            )

    # Soft hulls make the four tail triples T_i visually recoverable.
    for i in OMEGA:
        x, y = point_pos[i]
        svg.circle(x, y, 176, fill="#EBF7F6", stroke="#B6DEDA", sw=2,
                   stroke_dasharray="7 8")
        svg.text(x - 151, y - 136, f"T{i}", size=20, fill=ARC_INK, weight=700)

    pos: dict[str, tuple[float, float]] = {f"a{i}": point_pos[i] for i in OMEGA}
    pos.update({f"b{i}{j}": arc_pos[i, j] for i in OMEGA for j in OMEGA if i != j})

    def draw_edge_set(kind: str, edges: set[tuple[str, str]], color: str, sw: float,
                      dash: str | None = None, opacity: float = 1.0) -> None:
        for u, v in sorted(edges):
            x1, y1 = pos[u]
            x2, y2 = pos[v]
            extra: dict[str, object] = {
                "id": f"edge-{kind}-{u}-{v}",
                "class_": f"edge edge-{kind}",
                "data_kind": kind,
                "data_u": u,
                "data_v": v,
                "stroke_linecap": "round",
                "opacity": opacity,
            }
            if dash:
                extra["stroke_dasharray"] = dash
            svg.group_start(**extra)
            svg.line(x1, y1, x2, y2, stroke=color, sw=sw)
            svg.group_end()

    draw_edge_set("incidence", INCIDENCE, INC_BLUE, 3.0, opacity=0.62)
    draw_edge_set("tail", TAIL_TRIANGLES, TAIL_TEAL, 4.8, opacity=0.90)
    draw_edge_set("matching", PARITY_MATCHING, MATCH_MAGENTA, 5.0, dash="13 10", opacity=0.95)

    for i in OMEGA:
        v = f"a{i}"
        x, y = pos[v]
        svg.group_start(id=f"vertex-{v}", class_="vertex vertex-point", data_vertex=v, data_kind="point")
        svg.circle(x, y, 36, fill=POINT_BLUE, stroke=WHITE, sw=5, filter="url(#shadow)")
        svg.text(x, y + 8, pretty_vertex(v), size=25, fill=WHITE, weight=750, anchor="middle")
        svg.group_end()

    for i in OMEGA:
        for j in OMEGA:
            if i == j:
                continue
            v = f"b{i}{j}"
            x, y = pos[v]
            svg.group_start(id=f"vertex-{v}", class_="vertex vertex-arc", data_vertex=v, data_kind="arc")
            svg.circle(x, y, 29, fill=WHITE, stroke=ARC_INK, sw=3.5, filter="url(#shadow)")
            svg.text(x, y + 7, pretty_vertex(v), size=20, fill=ARC_INK, weight=700, anchor="middle")
            svg.group_end()

    # Legend and exact matching table.
    lx = 1280
    svg.rect(lx, 154, 465, 945, r=24, fill=WHITE, stroke=BORDER, sw=2, filter="url(#shadow)")
    svg.text(lx + 34, 205, "Definition and audit key", size=27, weight=750)
    svg.line(lx + 34, 228, lx + 431, 228, stroke=BORDER, sw=2)

    svg.circle(lx + 61, 275, 21, fill=POINT_BLUE, stroke=WHITE, sw=3)
    svg.text(lx + 61, 282, "aᵢ", size=17, fill=WHITE, weight=750, anchor="middle")
    svg.text(lx + 101, 282, "4 point vertices", size=21, weight=650)
    svg.text(lx + 101, 307, "degree 6", size=17, fill=MUTED)

    svg.circle(lx + 61, 355, 19, fill=WHITE, stroke=ARC_INK, sw=3)
    svg.text(lx + 61, 361, "bᵢⱼ", size=14, fill=ARC_INK, weight=700, anchor="middle")
    svg.text(lx + 101, 361, "12 oriented arcs", size=21, weight=650)
    svg.text(lx + 101, 386, "i ≠ j; degree 5", size=17, fill=MUTED)

    y0 = 445
    styles = [
        (INC_BLUE, None, "incidence: bᵢⱼ—aᵢ and bᵢⱼ—aⱼ", "24 edges"),
        (TAIL_TEAL, None, "tail triangles: each Tᵢ is K₃", "12 edges"),
        (MATCH_MAGENTA, "13 10", "even-parity perfect matching", "6 edges"),
    ]
    for q, (color, dash, label, count) in enumerate(styles):
        yy = y0 + 73 * q
        extra = {"stroke_dasharray": dash} if dash else {}
        svg.line(lx + 39, yy, lx + 107, yy, stroke=color, sw=5, stroke_linecap="round", **extra)
        svg.text(lx + 127, yy - 3, label, size=18, weight=650)
        svg.text(lx + 127, yy + 22, count, size=16, fill=MUTED)

    svg.rect(lx + 29, 660, 407, 260, r=16, fill=MATCH_PALE, stroke="#E7A8C8", sw=1.5)
    svg.text(lx + 49, 697, "Parity matching (all six pairs)", size=20, weight=750, fill="#7D2050")
    matches = sorted(PARITY_MATCHING)
    for idx, (u, v) in enumerate(matches):
        col, row = idx // 3, idx % 3
        svg.text(lx + 55 + 198 * col, 738 + 54 * row,
                 f"{pretty_vertex(u)} — {pretty_vertex(v)}", size=21, weight=650, family=MONO)
    svg.text(lx + 49, 895, "bᵢⱼ—bₖₗ  ⇔  (i,j,k,l) is even", size=17, fill="#7D2050")

    svg.rect(lx + 29, 946, 407, 118, r=16, fill=GREEN_PALE, stroke="#A7DCC9", sw=1.5)
    svg.text(lx + 49, 982, "Exact totals", size=19, weight=750, fill="#0D6749")
    svg.text(lx + 49, 1017, "|V(Q)| = 16     |E(Q)| = 42", size=23, weight=700, family=MONO)
    svg.text(lx + 49, 1048, "Aut(Q) ≅ A₄  (even point permutations)", size=17, fill="#0D6749")

    svg.text(64, 1157,
             "Each dashed edge joins complementary oriented arcs; the tail triangles identify the four indices intrinsically.",
             size=19, fill=MUTED)
    svg.write(path)


def format_weight(c: int) -> str:
    if c == 0:
        return "t"
    if c > 0:
        return f"t+{c}"
    return f"t−{abs(c)}"


def draw_weight_vector(svg: SVG, x: float, y: float, constants: tuple[int, ...], *,
                       title: str, highlights: set[int] | None = None,
                       width: float = 73, gap: float = 9) -> None:
    highlights = highlights or set()
    svg.text(x, y - 19, title, size=18, weight=700)
    for i, value in enumerate(constants):
        xx = x + i * (width + gap)
        is_highlight = i in highlights
        fill = GOLD_PALE if is_highlight else WHITE
        stroke = GOLD if is_highlight else BORDER
        sw = 2.8 if is_highlight else 1.5
        svg.rect(xx, y, width, 57, r=11, fill=fill, stroke=stroke, sw=sw)
        svg.text(xx + width / 2, y + 35, format_weight(value), size=19, weight=720, anchor="middle")
        svg.text(xx + width / 2, y + 79, f"a{i}", size=15, fill=MUTED, anchor="middle")


def cycle_name(p: tuple[int, ...]) -> str:
    if p == (0, 1, 2, 3):
        return "id"
    if p == (1, 2, 0, 3):
        return "(0 1 2)"
    if p == (1, 0, 3, 2):
        return "(0 1)(2 3)"
    raise ValueError(p)


def build_parity_figure(path: Path) -> None:
    svg = SVG(
        3840, 2160, 1920, 1080,
        "Independent blow-up and parity release",
        "A talk-slide schematic showing independent graph blow-up and the three even "
        "permutations that identify cards after a vertex deletion.",
    )
    svg.rect(0, 0, 1920, 1080, fill=PAPER)
    svg.text(52, 67, "How deletion releases the forbidden parity", size=43, weight=780)
    svg.text(54, 106,
             "The parents require an odd swap; each selected deletion hides a second odd swap, so their composition is allowed.",
             size=21, fill=MUTED)

    # Left panel: independent blow-up, exactly represented by a K_{3,4} example.
    svg.rect(48, 142, 535, 875, r=25, fill=WHITE, stroke=BORDER, sw=2, filter="url(#shadow)")
    svg.text(78, 192, "1  Independent blow-up", size=27, weight=760)
    svg.text(78, 226, "A quotient vertex becomes a false-twin fibre.", size=18, fill=MUTED)

    svg.text(131, 287, "u", size=22, weight=750, anchor="middle")
    svg.text(467, 287, "v", size=22, weight=750, anchor="middle")
    svg.circle(131, 330, 31, fill=POINT_BLUE, stroke=WHITE, sw=4)
    svg.circle(467, 330, 31, fill=ARC_INK, stroke=WHITE, sw=4)
    svg.line(164, 330, 434, 330, stroke=INK, sw=4, stroke_linecap="round")
    svg.text(299, 316, "uv ∈ E(Q)", size=18, fill=MUTED, anchor="middle")
    svg.line(299, 379, 299, 435, stroke=MUTED, sw=2.5, marker_end="url(#arrow-muted)")
    svg.text(316, 415, "replace", size=16, fill=MUTED)

    left_dots = [(151, 528), (151, 599), (151, 670)]
    right_dots = [(445, 500), (445, 557), (445, 614), (445, 671)]
    for x1, y1 in left_dots:
        for x2, y2 in right_dots:
            svg.line(x1, y1, x2, y2, stroke=INC_BLUE, sw=2.5, opacity=0.72)
    for x, y in left_dots:
        svg.circle(x, y, 18, fill=POINT_BLUE, stroke=WHITE, sw=3)
    for x, y in right_dots:
        svg.circle(x, y, 18, fill=ARC_INK, stroke=WHITE, sw=3)
    svg.rect(104, 473, 94, 233, r=34, fill="none", stroke=POINT_BLUE, sw=2.5, stroke_dasharray="7 7")
    svg.rect(398, 460, 94, 259, r=34, fill="none", stroke=ARC_INK, sw=2.5, stroke_dasharray="7 7")
    svg.text(151, 751, "Fᵤ", size=23, fill=POINT_BLUE, weight=750, anchor="middle")
    svg.text(151, 779, "w(u)=3", size=17, fill=MUTED, anchor="middle")
    svg.text(445, 751, "Fᵥ", size=23, fill=ARC_INK, weight=750, anchor="middle")
    svg.text(445, 779, "w(v)=4", size=17, fill=MUTED, anchor="middle")
    svg.text(299, 816, "uv becomes K₃,₄", size=20, weight=700, anchor="middle")

    svg.rect(78, 855, 475, 124, r=17, fill=POINT_PALE, stroke="#B8D5F5", sw=1.5)
    svg.text(99, 891, "No edges inside a fibre;", size=18, weight=680, fill="#194B85")
    svg.text(99, 919, "all edges across adjacent fibres.", size=18, weight=680, fill="#194B85")
    svg.text(99, 954, "Q false-twin-free  ⇒  every fibre is recoverable", size=16, fill="#194B85")

    # Right panel: exact parity-release data.
    rx = 615
    svg.rect(rx, 142, 1257, 875, r=25, fill=WHITE, stroke=BORDER, sw=2, filter="url(#shadow)")
    svg.text(rx + 31, 192, "2  Point-fibre weights and the parity obstruction", size=27, weight=760)
    svg.text(rx + 31, 226, "All twelve arc fibres have weight 1.  The four point fibres carry the displayed weights.",
             size=18, fill=MUTED)

    draw_weight_vector(svg, 657, 275, x_const, title="Gₜ")
    draw_weight_vector(svg, 1436, 275, y_const, title="Hₜ = τ·Gₜ")
    svg.line(1031, 309, 1377, 309, stroke=RED, sw=4.5, stroke_dasharray="10 8")
    svg.line(1194, 292, 1216, 326, stroke=RED, sw=5, stroke_linecap="round")
    svg.line(1216, 292, 1194, 326, stroke=RED, sw=5, stroke_linecap="round")
    svg.text(1205, 279, "τ=(0 1) is odd", size=20, fill=RED, weight=760, anchor="middle")
    svg.text(1205, 356, "τ ∉ Aut(Q)=A₄   ⇒   Gₜ ≄ Hₜ", size=18, fill=RED, weight=680, anchor="middle")

    svg.line(rx + 31, 401, rx + 1226, 401, stroke=BORDER, sw=2)
    svg.text(rx + 31, 438, "Delete one vertex: two consecutive weights coalesce", size=21, weight=740)
    svg.text(rx + 1226, 438, "deck contribution", size=16, fill=MUTED, anchor="end")

    source_rows = {
        1: (0, 0, 2, 3),
        2: (0, 1, 1, 3),
        3: (0, 1, 2, 2),
    }
    target_rows = {
        1: (0, 0, 2, 3),
        2: (1, 0, 1, 3),
        3: (1, 0, 2, 2),
    }
    source_highlights = {1: {0, 1}, 2: {1, 2}, 3: {2, 3}}
    target_highlights = {1: {0, 1}, 2: {0, 2}, 3: {2, 3}}
    y_rows = {1: 485, 2: 650, 3: 815}
    for k in (1, 2, 3):
        y = y_rows[k]
        sub = "₀₁₂₃"
        svg.group_start(id=f"card-row-k{k}", class_="card-row", data_k=k,
                        data_permutation="".join(map(str, H[k])))
        draw_weight_vector(
            svg, 657, y, source_rows[k], title=f"Gₜ − v,   v ∈ F(a{sub[k]})",
            highlights=source_highlights[k],
        )
        draw_weight_vector(
            svg, 1436, y, target_rows[k], title=f"Hₜ − w,   w ∈ F(a{sub[tau[k]]})",
            highlights=target_highlights[k],
        )
        svg.line(1031, y + 28, 1377, y + 28, stroke=GREEN, sw=4,
                 marker_end="url(#arrow-green)", stroke_linecap="round")
        h_label = cycle_name(H[k])
        svg.text(1200, y + 9, f"h{sub[k]}=τ∘({k-1} {k})={h_label}",
                 size=18, fill=GREEN, weight=760, anchor="middle")
        svg.text(1200, y + 64, "even  ∈ A₄", size=16, fill=GREEN, weight=680, anchor="middle")
        svg.rect(1771, y + 2, 74, 51, r=11, fill=GREEN_PALE, stroke="#A7DCC9", sw=1.5)
        svg.text(1808, y + 33, f"t+{k}", size=18, fill="#0D6749", weight=760, anchor="middle")
        svg.group_end()

    svg.rect(646, 966, 1195, 32, r=16, fill=GREEN_PALE, stroke="#A7DCC9", sw=1.5)
    svg.text(1244, 989,
             "common cards ≥ (t+1)+(t+2)+(t+3)=3t+6     •     t=15:  51 > 50",
             size=19, fill="#0D6749", weight=750, anchor="middle")
    svg.write(path)


FIBRE_COLORS = ("#2764AE", "#D78318", "#15847D", "#7956B3")
FIBRE_PALE = ("#E4EFFF", "#FFF0D8", "#E2F5F2", "#EEE8FA")


def build_full_counterexample_figure(path: Path) -> None:
    """Draw both literal 78-vertex parents, including every edge."""
    svg = SVG(
        3840, 2160, 1920, 1080,
        "The full 78-vertex BBF counterexample",
        "Side-by-side exact drawings of G_15 and H_15. Every one of the 78 "
        "vertices and 414 edges in each graph is individually present.",
    )
    svg.rect(0, 0, 1920, 1080, fill=PAPER)
    svg.text(54, 63, "The full counterexample — every vertex and every edge", size=42, weight=780)
    svg.text(
        56, 104,
        "Two nonisomorphic 78-vertex graphs share 51 vertex-deleted cards; the proposed bound is 50.",
        size=21, fill=MUTED,
    )

    panels = {
        "G": (50.0, (15, 16, 17, 18), "G₁₅"),
        "H": (1020.0, (16, 15, 17, 18), "H₁₅"),
    }

    def panel(parent: str, panel_x: float, weights: tuple[int, ...], display_name: str) -> None:
        panel_y, panel_w, panel_h = 138.0, 850.0, 736.0
        svg.rect(panel_x, panel_y, panel_w, panel_h, r=25, fill=WHITE,
                 stroke=BORDER, sw=2, filter="url(#shadow)")
        svg.text(panel_x + 30, panel_y + 49, display_name, size=30, weight=780)
        vector = ", ".join(map(str, weights))
        svg.text(
            panel_x + 110, panel_y + 47,
            f"point-fibre sizes  ({vector});  all 12 arc fibres have size 1",
            size=17, fill=MUTED,
        )
        svg.rect(panel_x + 654, panel_y + 20, 166, 43, r=13,
                 fill=GREEN_PALE, stroke="#A7DCC9", sw=1.4)
        svg.text(panel_x + 737, panel_y + 48, "78 vertices • 414 edges",
                 size=15, fill="#0D6749", weight=760, anchor="middle")

        point_centers = {
            0: (panel_x + 180.0, panel_y + 230.0),
            1: (panel_x + 670.0, panel_y + 230.0),
            2: (panel_x + 180.0, panel_y + 556.0),
            3: (panel_x + 670.0, panel_y + 556.0),
        }
        graph_center = (panel_x + 425.0, panel_y + 393.0)
        arc_positions: dict[str, tuple[float, float]] = {}
        for i in OMEGA:
            px, py = point_centers[i]
            cx, cy = graph_center
            base_x = px + 0.49 * (cx - px)
            base_y = py + 0.49 * (cy - py)
            dx, dy = cx - px, cy - py
            length = hypot(dx, dy)
            perp_x, perp_y = -dy / length, dx / length
            for offset, j in zip((-23.0, 0.0, 23.0), (x for x in OMEGA if x != i)):
                arc_positions[f"b{i}{j}"] = (
                    base_x + offset * perp_x,
                    base_y + offset * perp_y,
                )

        clones: dict[str, tuple[str, ...]] = {}
        positions: dict[str, tuple[float, float]] = {}
        for i, weight in enumerate(weights):
            fibre = f"a{i}"
            ids = tuple(f"{fibre}:{clone:02d}" for clone in range(weight))
            clones[fibre] = ids
            center_x, center_y = point_centers[i]
            rows = (weight + 5) // 6
            for clone, vertex in enumerate(ids):
                row, column = divmod(clone, 6)
                row_size = min(6, weight - 6 * row)
                x0 = center_x - 7.5 * (row_size - 1)
                y0 = center_y - 8.5 * (rows - 1)
                positions[vertex] = (x0 + 15.0 * column, y0 + 17.0 * row)
            svg.group_start(
                class_="full-fibre", data_parent=parent, data_fibre=fibre,
                data_weight=weight,
            )
            svg.rect(center_x - 69, center_y - 54, 138, 108, r=21,
                     fill=FIBRE_PALE[i], stroke=FIBRE_COLORS[i], sw=2.2,
                     opacity=0.97)
            svg.group_end()

        for i in OMEGA:
            for j in OMEGA:
                if i == j:
                    continue
                fibre = f"b{i}{j}"
                clones[fibre] = (fibre,)
                positions[fibre] = arc_positions[fibre]

        def expanded_kind(quotient_edge: tuple[str, str]) -> str:
            if quotient_edge in INCIDENCE:
                return "incidence"
            if quotient_edge in TAIL_TRIANGLES:
                return "tail"
            assert quotient_edge in PARITY_MATCHING
            return "matching"

        # Every quotient edge is expanded literally. There are 396 incidence
        # edges, 12 tail-triangle edges, and 6 parity-matching edges.
        for quotient_edge in sorted(ALL_EDGES):
            left_fibre, right_fibre = quotient_edge
            kind = expanded_kind(quotient_edge)
            for left in clones[left_fibre]:
                for right in clones[right_fibre]:
                    u, v = sorted((left, right))
                    x1, y1 = positions[left]
                    x2, y2 = positions[right]
                    if kind == "incidence":
                        point_fibre = left_fibre if left_fibre.startswith("a") else right_fibre
                        color = FIBRE_COLORS[int(point_fibre[1])]
                        sw, opacity, dash = 0.75, 0.17, None
                    elif kind == "tail":
                        color, sw, opacity, dash = TAIL_TEAL, 2.4, 0.88, None
                    else:
                        color, sw, opacity, dash = MATCH_MAGENTA, 2.5, 0.92, "8 6"
                    extra: dict[str, object] = {
                        "class_": "full-edge",
                        "data_parent": parent,
                        "data_u": u,
                        "data_v": v,
                        "data_kind": kind,
                    }
                    svg.group_start(**extra)
                    line_extra: dict[str, object] = {
                        "stroke_linecap": "round",
                        "opacity": opacity,
                    }
                    if dash:
                        line_extra["stroke_dasharray"] = dash
                    svg.line(x1, y1, x2, y2, stroke=color, sw=sw, **line_extra)
                    svg.group_end()

        # Draw every actual vertex over the edge field.
        for i, weight in enumerate(weights):
            fibre = f"a{i}"
            center_x, center_y = point_centers[i]
            svg.text(center_x, center_y - 69, f"F(a{i})  •  {weight} vertices",
                     size=16, fill=FIBRE_COLORS[i], weight=760, anchor="middle")
            for vertex in clones[fibre]:
                x, y = positions[vertex]
                svg.group_start(
                    class_="full-vertex", data_parent=parent, data_vertex=vertex,
                    data_fibre=fibre, data_kind="point-clone",
                )
                svg.circle(x, y, 5.3, fill=FIBRE_COLORS[i], stroke=WHITE, sw=1.2)
                svg.group_end()

        for i in OMEGA:
            for j in OMEGA:
                if i == j:
                    continue
                vertex = f"b{i}{j}"
                x, y = positions[vertex]
                svg.group_start(
                    class_="full-vertex", data_parent=parent, data_vertex=vertex,
                    data_fibre=vertex, data_kind="arc",
                )
                svg.circle(x, y, 9.2, fill=WHITE, stroke=ARC_INK, sw=2.2)
                svg.text(x, y + 2.7, f"{i}{j}", size=7.2, fill=ARC_INK,
                         weight=760, anchor="middle", family=MONO)
                svg.group_end()

        # Panel-local legend.
        legend_y = panel_y + 690
        svg.line(panel_x + 34, legend_y, panel_x + 94, legend_y,
                 stroke=FIBRE_COLORS[0], sw=2.2, opacity=0.55)
        svg.text(panel_x + 106, legend_y + 6, "396 incidence edges", size=14, fill=MUTED)
        svg.line(panel_x + 292, legend_y, panel_x + 352, legend_y,
                 stroke=TAIL_TEAL, sw=3)
        svg.text(panel_x + 364, legend_y + 6, "12 tail edges", size=14, fill=MUTED)
        svg.line(panel_x + 517, legend_y, panel_x + 577, legend_y,
                 stroke=MATCH_MAGENTA, sw=3, stroke_dasharray="8 6")
        svg.text(panel_x + 589, legend_y + 6, "6 parity edges", size=14, fill=MUTED)

    for parent, (panel_x, weights, name) in panels.items():
        panel(parent, panel_x, weights, name)

    # Explanatory footer keeps the literal drawings tied to the deck claim.
    svg.rect(50, 904, 1820, 125, r=22, fill=WHITE, stroke=BORDER, sw=2)
    svg.text(78, 940, "Why the pair works", size=20, weight=780)
    svg.text(
        78, 971,
        "The sizes of F(a₀) and F(a₁) are swapped by τ=(0 1), an odd permutation not in Aut(Q)=A₄.",
        size=16, fill=MUTED,
    )
    svg.text(78, 1001, "So the two full graphs above are not isomorphic.", size=16,
             fill=RED, weight=700)

    chips = (
        ("delete a₁ ↔ a₀", "16 cards"),
        ("delete a₂ ↔ a₂", "17 cards"),
        ("delete a₃ ↔ a₃", "18 cards"),
    )
    for index, (label, count) in enumerate(chips):
        x = 770 + 214 * index
        svg.rect(x, 934, 196, 66, r=15, fill=GREEN_PALE, stroke="#A7DCC9", sw=1.5)
        svg.text(x + 98, 961, label, size=14, fill="#0D6749",
                 weight=700, anchor="middle")
        svg.text(x + 98, 987, count, size=17, fill="#0D6749",
                 weight=780, anchor="middle")

    svg.rect(1435, 927, 403, 79, r=18, fill=MATCH_PALE, stroke="#E7A8C8", sw=1.8)
    svg.text(1636, 958, "16 + 17 + 18 = 51 common cards", size=18,
             fill="#7D2050", weight=780, anchor="middle")
    svg.text(1636, 987, "51  >  50  (the BBF bound)", size=19,
             fill="#7D2050", weight=800, anchor="middle")

    svg.text(
        960, 1058,
        "Exact compressed layout: all vertices and edges are literal; only their geometric positions are illustrative.",
        size=15, fill=MUTED, anchor="middle",
    )
    svg.write(path)


def main() -> None:
    build_quotient_figure(HERE / "quotient_graph.svg")
    build_parity_figure(HERE / "parity_release.svg")
    build_full_counterexample_figure(HERE / "full_counterexample.svg")
    print("generated quotient_graph.svg, parity_release.svg, and full_counterexample.svg")
    print("verified |V|=16, |E|=42, degree sequence 6^4 5^12")
    print("verified all six even-parity matching edges")
    print("verified h_k(x-e_k)=y-e_tau(k) for k=1,2,3")


if __name__ == "__main__":
    main()
