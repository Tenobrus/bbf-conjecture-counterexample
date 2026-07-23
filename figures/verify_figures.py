#!/usr/bin/env python3
"""Independent structural audit of the generated BBF SVG figures."""

from __future__ import annotations

from itertools import combinations
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
OMEGA = range(4)
GROUP = re.compile(r"<g\b[^>]*>")
ATTRIBUTE = re.compile(r'([:\w-]+)="([^"]*)"')


def svg_groups(path: Path) -> list[dict[str, str]]:
    """Parse generated <g> attributes without third-party XML dependencies."""
    source = path.read_text(encoding="utf-8")
    assert source.startswith('<?xml version="1.0" encoding="UTF-8"?>')
    assert source.rstrip().endswith("</svg>")
    return [dict(ATTRIBUTE.findall(tag)) for tag in GROUP.findall(source)]


def canonical(u: str, v: str) -> tuple[str, str]:
    return tuple(sorted((u, v)))


def parity(values: tuple[int, ...]) -> int:
    return sum(
        values[i] > values[j]
        for i in range(len(values))
        for j in range(i + 1, len(values))
    ) % 2


def parse_quotient() -> None:
    vertices: dict[str, str] = {}
    seen: dict[str, set[tuple[str, str]]] = {"incidence": set(), "tail": set(), "matching": set()}
    for group in svg_groups(HERE / "quotient_graph.svg"):
        if "data-vertex" in group:
            v = group["data-vertex"]
            assert v not in vertices
            vertices[v] = group["data-kind"]
        if "data-u" in group:
            kind = group["data-kind"]
            assert kind in seen
            uv = canonical(group["data-u"], group["data-v"])
            assert uv not in seen[kind]
            seen[kind].add(uv)

    expected_vertices = {f"a{i}": "point" for i in OMEGA}
    expected_vertices.update({f"b{i}{j}": "arc" for i in OMEGA for j in OMEGA if i != j})
    assert vertices == expected_vertices

    expected_incidence = set()
    expected_tail = set()
    expected_matching = set()
    for i in OMEGA:
        heads = [j for j in OMEGA if j != i]
        for j in heads:
            expected_incidence.add(canonical(f"a{i}", f"b{i}{j}"))
            expected_incidence.add(canonical(f"a{j}", f"b{i}{j}"))
        for j, k in combinations(heads, 2):
            expected_tail.add(canonical(f"b{i}{j}", f"b{i}{k}"))
    for i in OMEGA:
        for j in OMEGA:
            if i == j:
                continue
            rem = [x for x in OMEGA if x not in (i, j)]
            k, l = rem
            if parity((i, j, k, l)):
                k, l = l, k
            assert parity((i, j, k, l)) == 0
            expected_matching.add(canonical(f"b{i}{j}", f"b{k}{l}"))

    assert seen == {
        "incidence": expected_incidence,
        "tail": expected_tail,
        "matching": expected_matching,
    }
    all_edges = set().union(*seen.values())
    assert len(all_edges) == 42
    deg = {v: 0 for v in vertices}
    for u, v in all_edges:
        deg[u] += 1
        deg[v] += 1
    assert sorted(deg.values()) == [5] * 12 + [6] * 4


def transported(weights: tuple[int, ...], p: tuple[int, ...]) -> tuple[int, ...]:
    out = [0] * 4
    for i, value in enumerate(weights):
        out[p[i]] = value
    return tuple(out)


def parse_parity_slide() -> None:
    rows: dict[int, tuple[int, ...]] = {}
    for group in svg_groups(HERE / "parity_release.svg"):
        if group.get("class") == "card-row":
            k = int(group["data-k"])
            p = tuple(map(int, group["data-permutation"]))
            rows[k] = p
    assert rows == {
        1: (0, 1, 2, 3),
        2: (1, 2, 0, 3),
        3: (1, 0, 3, 2),
    }
    tau = (1, 0, 2, 3)
    x = (0, 1, 2, 3)
    y = transported(x, tau)
    for k, h in rows.items():
        assert parity(h) == 0
        gx = list(x)
        gx[k] -= 1
        hy = list(y)
        hy[tau[k]] -= 1
        assert transported(tuple(gx), h) == tuple(hy)


def parse_full_counterexample() -> None:
    parents = ("G", "H")
    actual_vertices: dict[str, set[str]] = {parent: set() for parent in parents}
    actual_edges: dict[str, dict[str, set[tuple[str, str]]]] = {
        parent: {"incidence": set(), "tail": set(), "matching": set()}
        for parent in parents
    }
    actual_weights: dict[str, dict[str, int]] = {parent: {} for parent in parents}

    for group in svg_groups(HERE / "full_counterexample.svg"):
        if group.get("class") == "full-fibre":
            parent = group["data-parent"]
            fibre = group["data-fibre"]
            assert parent in parents and fibre not in actual_weights[parent]
            actual_weights[parent][fibre] = int(group["data-weight"])
        elif group.get("class") == "full-vertex":
            parent = group["data-parent"]
            vertex = group["data-vertex"]
            assert parent in parents and vertex not in actual_vertices[parent]
            actual_vertices[parent].add(vertex)
        elif group.get("class") == "full-edge":
            parent = group["data-parent"]
            kind = group["data-kind"]
            uv = canonical(group["data-u"], group["data-v"])
            assert parent in parents and kind in actual_edges[parent]
            assert uv not in actual_edges[parent][kind]
            actual_edges[parent][kind].add(uv)

    expected_weights = {
        "G": (15, 16, 17, 18),
        "H": (16, 15, 17, 18),
    }

    quotient_edges: dict[str, set[tuple[str, str]]] = {
        "incidence": set(),
        "tail": set(),
        "matching": set(),
    }
    for i in OMEGA:
        heads = [j for j in OMEGA if j != i]
        for j in heads:
            quotient_edges["incidence"].add(canonical(f"a{i}", f"b{i}{j}"))
            quotient_edges["incidence"].add(canonical(f"a{j}", f"b{i}{j}"))
        for j, k in combinations(heads, 2):
            quotient_edges["tail"].add(canonical(f"b{i}{j}", f"b{i}{k}"))
    for i in OMEGA:
        for j in OMEGA:
            if i == j:
                continue
            remaining = [x for x in OMEGA if x not in (i, j)]
            k, ell = remaining
            if parity((i, j, k, ell)):
                k, ell = ell, k
            quotient_edges["matching"].add(canonical(f"b{i}{j}", f"b{k}{ell}"))

    for parent, weights in expected_weights.items():
        fibres: dict[str, tuple[str, ...]] = {}
        for i, weight in enumerate(weights):
            fibre = f"a{i}"
            fibres[fibre] = tuple(f"{fibre}:{clone:02d}" for clone in range(weight))
        for i in OMEGA:
            for j in OMEGA:
                if i != j:
                    fibre = f"b{i}{j}"
                    fibres[fibre] = (fibre,)

        expected_vertices = set().union(*map(set, fibres.values()))
        expected_edges: dict[str, set[tuple[str, str]]] = {
            kind: {
                canonical(left, right)
                for left_fibre, right_fibre in quotient_edges[kind]
                for left in fibres[left_fibre]
                for right in fibres[right_fibre]
            }
            for kind in quotient_edges
        }
        assert actual_weights[parent] == {
            f"a{i}": weight for i, weight in enumerate(weights)
        }
        assert actual_vertices[parent] == expected_vertices
        assert actual_edges[parent] == expected_edges
        assert len(actual_vertices[parent]) == 78
        assert {kind: len(edges) for kind, edges in actual_edges[parent].items()} == {
            "incidence": 396,
            "tail": 12,
            "matching": 6,
        }
        assert len(set().union(*actual_edges[parent].values())) == 414


def verify_derived_files() -> None:
    for stem in ("quotient_graph", "parity_release", "full_counterexample"):
        for suffix in (".svg", ".pdf", ".png"):
            path = HERE / f"{stem}{suffix}"
            assert path.is_file() and path.stat().st_size > 1000, path


def main() -> None:
    parse_quotient()
    parse_parity_slide()
    parse_full_counterexample()
    verify_derived_files()
    print("PASS: SVG edge sets exactly match the three quotient rules")
    print("PASS: 16 vertices, 42 edges, degrees 6^4 5^12")
    print("PASS: all displayed card transports are even and coordinate-exact")
    print("PASS: both full parents contain exactly 78 vertices and 414 literal edges")
    print("PASS: SVG/PDF/high-resolution PNG deliverables are present")


if __name__ == "__main__":
    main()
