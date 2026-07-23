#!/usr/bin/env python3
"""Standalone verifier for the 78-vertex BBF counterexample.

Dependencies: Python standard library only.  If nauty's ``labelg`` is on
PATH, the script additionally canonicalizes the expanded ordinary graphs and
checks its answers against the internal exact isomorphism engine.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
import hashlib
from itertools import permutations
from pathlib import Path
import shutil
import subprocess
from typing import Dict, FrozenSet, Iterable, Iterator, List, Optional, Sequence, Tuple


if not __debug__:
    raise RuntimeError(
        "verification assertions are disabled; rerun Python without -O or PYTHONOPTIMIZE"
    )


Graph = Tuple[FrozenSet[int], ...]
QLabel = Tuple[object, ...]
Clone = Tuple[int, int]

PACKET_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PACKET_ROOT / "data"
TAU = (1, 0, 2, 3)


def parity(values: Sequence[int]) -> int:
    return sum(
        values[i] > values[j]
        for i in range(len(values))
        for j in range(i + 1, len(values))
    ) % 2


def edge_count(graph: Graph) -> int:
    return sum(map(len, graph)) // 2


def connected(graph: Graph) -> bool:
    if not graph:
        return True
    seen = {0}
    frontier = [0]
    while frontier:
        vertex = frontier.pop()
        for neighbor in graph[vertex]:
            if neighbor not in seen:
                seen.add(neighbor)
                frontier.append(neighbor)
    return len(seen) == len(graph)


def color_refinement_cell_counts(graph: Graph) -> Tuple[int, ...]:
    """Return degree-seeded 1-WL cell counts through stabilization."""
    colors = tuple(map(len, graph))
    counts = [len(set(colors))]
    while True:
        signatures = tuple(
            (colors[vertex], tuple(sorted(colors[neighbor] for neighbor in graph[vertex])))
            for vertex in range(len(graph))
        )
        palette = {
            signature: index for index, signature in enumerate(sorted(set(signatures)))
        }
        new_colors = tuple(palette[signature] for signature in signatures)
        if new_colors == colors:
            return tuple(counts)
        colors = new_colors
        counts.append(len(set(colors)))


def puncture_neighborhood_separation(graph: Graph, deleted: int) -> int:
    """Minimum symmetric difference of open neighborhoods after deleting one vertex."""
    remaining = [vertex for vertex in range(len(graph)) if vertex != deleted]
    return min(
        len((graph[left] - {deleted}) ^ (graph[right] - {deleted}))
        for offset, left in enumerate(remaining)
        for right in remaining[offset + 1 :]
    )


def delete_vertex(graph: Graph, deleted: int) -> Graph:
    old_vertices = [vertex for vertex in range(len(graph)) if vertex != deleted]
    new_number = {old: new for new, old in enumerate(old_vertices)}
    return tuple(
        frozenset(new_number[neighbor] for neighbor in graph[old] if neighbor != deleted)
        for old in old_vertices
    )


def quotient_graph() -> Tuple[Graph, Tuple[QLabel, ...], Dict[QLabel, int]]:
    labels: Tuple[QLabel, ...] = tuple(("a", i) for i in range(4)) + tuple(
        ("b", i, j) for i in range(4) for j in range(4) if i != j
    )
    number = {label: index for index, label in enumerate(labels)}
    adjacency = [set() for _ in labels]

    def join(left: QLabel, right: QLabel) -> None:
        u, v = number[left], number[right]
        assert u != v
        adjacency[u].add(v)
        adjacency[v].add(u)

    for i in range(4):
        outgoing = [("b", i, j) for j in range(4) if j != i]
        join(outgoing[0], outgoing[1])
        join(outgoing[0], outgoing[2])
        join(outgoing[1], outgoing[2])

    for i in range(4):
        for j in range(4):
            if i == j:
                continue
            arc = ("b", i, j)
            join(arc, ("a", i))
            join(arc, ("a", j))
            complement = [value for value in range(4) if value not in (i, j)]
            k, ell = complement
            if parity((i, j, k, ell)) == 1:
                k, ell = ell, k
            join(arc, ("b", k, ell))

    return tuple(frozenset(row) for row in adjacency), labels, number


def natural_q_map(
    permutation: Sequence[int], labels: Sequence[QLabel], number: Dict[QLabel, int]
) -> Tuple[int, ...]:
    result = []
    for label in labels:
        if label[0] == "a":
            image = ("a", permutation[int(label[1])])
        else:
            image = (
                "b",
                permutation[int(label[1])],
                permutation[int(label[2])],
            )
        result.append(number[image])
    return tuple(result)


def graph_map_is_valid(source: Graph, target: Graph, image: Sequence[int]) -> bool:
    if len(source) != len(target) or sorted(image) != list(range(len(target))):
        return False
    return all(
        ((v in source[u]) == (image[v] in target[image[u]]))
        for u in range(len(source))
        for v in range(len(source))
    )


def stable_pair_colors(
    left: Graph,
    right: Graph,
    initial_left: Optional[Sequence[object]] = None,
    initial_right: Optional[Sequence[object]] = None,
) -> Optional[Tuple[Tuple[int, ...], Tuple[int, ...]]]:
    if len(left) != len(right):
        return None
    if initial_left is None:
        left_colors: List[object] = [(len(row),) for row in left]
    else:
        left_colors = list(initial_left)
    if initial_right is None:
        right_colors: List[object] = [(len(row),) for row in right]
    else:
        right_colors = list(initial_right)
    if Counter(left_colors) != Counter(right_colors):
        return None

    while True:
        left_signatures = [
            (
                left_colors[v],
                tuple(sorted((left_colors[w] for w in left[v]), key=repr)),
            )
            for v in range(len(left))
        ]
        right_signatures = [
            (
                right_colors[v],
                tuple(sorted((right_colors[w] for w in right[v]), key=repr)),
            )
            for v in range(len(right))
        ]
        signatures = sorted(set(left_signatures + right_signatures), key=repr)
        identifier = {signature: index for index, signature in enumerate(signatures)}
        new_left = [identifier[signature] for signature in left_signatures]
        new_right = [identifier[signature] for signature in right_signatures]
        if Counter(new_left) != Counter(new_right):
            return None
        old_color_count = len(set(left_colors + right_colors))
        new_color_count = len(signatures)
        left_colors, right_colors = new_left, new_right
        if new_color_count == old_color_count:
            return tuple(new_left), tuple(new_right)


def isomorphisms(
    left: Graph,
    right: Graph,
    initial_left: Optional[Sequence[object]] = None,
    initial_right: Optional[Sequence[object]] = None,
    limit: Optional[int] = None,
) -> Iterator[Tuple[int, ...]]:
    refined = stable_pair_colors(left, right, initial_left, initial_right)
    if refined is None:
        return
    left_colors, right_colors = refined
    mapping: Dict[int, int] = {}
    used = set()
    produced = 0

    def recurse() -> Iterator[Tuple[int, ...]]:
        nonlocal produced
        if limit is not None and produced >= limit:
            return
        if len(mapping) == len(left):
            image = tuple(mapping[v] for v in range(len(left)))
            assert graph_map_is_valid(left, right, image)
            produced += 1
            yield image
            return

        best_vertex = -1
        best_candidates: Optional[List[int]] = None
        best_mapped_neighbors = -1
        for vertex in range(len(left)):
            if vertex in mapping:
                continue
            candidates = []
            for target in range(len(right)):
                if target in used or right_colors[target] != left_colors[vertex]:
                    continue
                if all(
                    ((known in left[vertex]) == (mapping[known] in right[target]))
                    for known in mapping
                ):
                    candidates.append(target)
            if not candidates:
                return
            mapped_neighbors = sum(known in left[vertex] for known in mapping)
            if (
                best_candidates is None
                or len(candidates) < len(best_candidates)
                or (
                    len(candidates) == len(best_candidates)
                    and mapped_neighbors > best_mapped_neighbors
                )
            ):
                best_vertex = vertex
                best_candidates = candidates
                best_mapped_neighbors = mapped_neighbors

        assert best_candidates is not None
        for target in best_candidates:
            mapping[best_vertex] = target
            used.add(target)
            yield from recurse()
            used.remove(target)
            del mapping[best_vertex]
            if limit is not None and produced >= limit:
                return

    yield from recurse()


def false_twin_quotient(graph: Graph) -> Tuple[Graph, Tuple[int, ...]]:
    groups_by_neighborhood: Dict[FrozenSet[int], List[int]] = defaultdict(list)
    for vertex, neighbors in enumerate(graph):
        groups_by_neighborhood[neighbors].append(vertex)
    groups = sorted(groups_by_neighborhood.values(), key=min)
    class_of = {
        vertex: class_index
        for class_index, group in enumerate(groups)
        for vertex in group
    }
    quotient = [set() for _ in groups]
    for class_index, group in enumerate(groups):
        assert all(v not in graph[u] for u in group for v in group)
        for u in group:
            for v in graph[u]:
                other_class = class_of[v]
                assert other_class != class_index
                quotient[class_index].add(other_class)
    for left_class, left_group in enumerate(groups):
        for right_class, right_group in enumerate(groups):
            if left_class == right_class:
                continue
            values = {v in graph[u] for u in left_group for v in right_group}
            assert len(values) == 1
    return (
        tuple(frozenset(row) for row in quotient),
        tuple(len(group) for group in groups),
    )


def ordinary_isomorphism(left: Graph, right: Graph) -> Optional[Tuple[int, ...]]:
    left_q, left_weights = false_twin_quotient(left)
    right_q, right_weights = false_twin_quotient(right)
    return next(
        isomorphisms(left_q, right_q, left_weights, right_weights, limit=1),
        None,
    )


def blow_up(
    quotient: Graph, weights: Sequence[int]
) -> Tuple[Graph, Dict[Clone, int], Tuple[Clone, ...]]:
    clones = tuple(
        (quotient_vertex, clone_index)
        for quotient_vertex in range(len(quotient))
        for clone_index in range(weights[quotient_vertex])
    )
    number = {clone: index for index, clone in enumerate(clones)}
    adjacency = [set() for _ in clones]
    for clone, vertex in number.items():
        q_vertex = clone[0]
        for q_neighbor in quotient[q_vertex]:
            for clone_index in range(weights[q_neighbor]):
                adjacency[vertex].add(number[(q_neighbor, clone_index)])
    return tuple(frozenset(row) for row in adjacency), number, clones


def parent_weights(
    labels: Sequence[QLabel], parameter: int, mirrored: bool
) -> Tuple[int, ...]:
    weights = [1] * len(labels)
    number = {label: index for index, label in enumerate(labels)}
    for i in range(4):
        position = TAU[i] if mirrored else i
        weights[number[("a", position)]] = parameter + i
    return tuple(weights)


def graph6(graph: Graph) -> bytes:
    order = len(graph)
    if order <= 62:
        prefix = bytes((order + 63,))
    elif order <= 258047:
        prefix = bytes(
            (
                126,
                ((order >> 12) & 63) + 63,
                ((order >> 6) & 63) + 63,
                (order & 63) + 63,
            )
        )
    else:
        raise ValueError("graph order exceeds this verifier's graph6 range")
    bits = []
    for column in range(1, order):
        for row in range(column):
            bits.append(int(column in graph[row]))
    while len(bits) % 6:
        bits.append(0)
    body = bytearray()
    for start in range(0, len(bits), 6):
        value = 0
        for bit in bits[start : start + 6]:
            value = 2 * value + bit
        body.append(value + 63)
    return prefix + bytes(body)


def labelg_keys(graphs: Sequence[Graph], executable: str) -> Tuple[bytes, ...]:
    encoded = b"\n".join(graph6(graph) for graph in graphs) + b"\n"
    process = subprocess.run(
        [executable, "-q"], input=encoded, capture_output=True, check=True
    )
    keys = tuple(process.stdout.splitlines())
    assert len(keys) == len(graphs), process.stderr.decode("utf-8", "replace")
    return keys


@dataclass(frozen=True)
class Card:
    side: str
    quotient_vertex: int
    multiplicity: int
    deleted_clone: Clone
    graph: Graph


def representative_cards(
    side: str,
    parent: Graph,
    weights: Sequence[int],
    clone_number: Dict[Clone, int],
) -> List[Card]:
    cards = []
    for quotient_vertex, multiplicity in enumerate(weights):
        deleted_clone = (quotient_vertex, multiplicity - 1)
        cards.append(
            Card(
                side,
                quotient_vertex,
                multiplicity,
                deleted_clone,
                delete_vertex(parent, clone_number[deleted_clone]),
            )
        )
    return cards


def classify_cards(cards: Sequence[Card]) -> Tuple[List[int], List[Card]]:
    representatives: List[Card] = []
    type_of = []
    for card in cards:
        card_type = None
        for index, representative in enumerate(representatives):
            if ordinary_isomorphism(card.graph, representative.graph) is not None:
                card_type = index
                break
        if card_type is None:
            card_type = len(representatives)
            representatives.append(card)
        type_of.append(card_type)
    return type_of, representatives


def verify_literal_card_map(
    quotient: Graph,
    labels: Sequence[QLabel],
    number: Dict[QLabel, int],
    left_parent: Graph,
    right_parent: Graph,
    left_clone_number: Dict[Clone, int],
    right_clone_number: Dict[Clone, int],
    left_deleted_point: int,
    right_deleted_point: int,
    permutation: Sequence[int],
    left_weights: Sequence[int],
    right_weights: Sequence[int],
) -> None:
    q_map = natural_q_map(permutation, labels, number)
    assert parity(permutation) == 0
    assert graph_map_is_valid(quotient, quotient, q_map)
    left_deleted = (
        number[("a", left_deleted_point)],
        left_weights[number[("a", left_deleted_point)]] - 1,
    )
    right_deleted = (
        number[("a", right_deleted_point)],
        right_weights[number[("a", right_deleted_point)]] - 1,
    )
    left_deleted_vertex = left_clone_number[left_deleted]
    right_deleted_vertex = right_clone_number[right_deleted]
    image: Dict[int, int] = {}
    for clone, source_vertex in left_clone_number.items():
        if clone == left_deleted:
            continue
        target_clone = (q_map[clone[0]], clone[1])
        assert target_clone != right_deleted
        assert target_clone in right_clone_number
        image[source_vertex] = right_clone_number[target_clone]
    expected_target = set(range(len(right_parent))) - {right_deleted_vertex}
    assert set(image.values()) == expected_target
    assert all(
        ((v in left_parent[u]) == (image[v] in right_parent[image[u]]))
        for u in image
        for v in image
    )


def verify_quotient_facts(
    quotient: Graph, labels: Sequence[QLabel], number: Dict[QLabel, int]
) -> Dict[str, object]:
    assert len(quotient) == 16
    assert edge_count(quotient) == 42
    assert connected(quotient)
    assert Counter(map(len, quotient)) == Counter({5: 12, 6: 4})
    assert len({row for row in quotient}) == 16

    automorphisms = list(isomorphisms(quotient, quotient))
    assert len(automorphisms) == 12
    induced = set()
    for image in automorphisms:
        point_permutation = tuple(
            int(labels[image[number[("a", i)]]][1]) for i in range(4)
        )
        assert parity(point_permutation) == 0
        assert image == natural_q_map(point_permutation, labels, number)
        induced.add(point_permutation)
    assert len(induced) == 12

    for deleted in range(len(quotient)):
        punctured = delete_vertex(quotient, deleted)
        assert len({row for row in punctured}) == len(punctured)
        assert puncture_neighborhood_separation(quotient, deleted) >= 5
    point_puncture = delete_vertex(quotient, number[("a", 0)])
    arc_puncture = delete_vertex(quotient, number[("b", 0, 1)])
    assert puncture_neighborhood_separation(quotient, number[("a", 0)]) == 5
    assert puncture_neighborhood_separation(quotient, number[("b", 0, 1)]) == 5
    assert Counter(map(len, point_puncture)) == Counter({4: 6, 5: 6, 6: 3})
    assert Counter(map(len, arc_puncture)) == Counter({4: 3, 5: 10, 6: 2})
    assert color_refinement_cell_counts(arc_puncture) == (3, 8, 14, 15)
    assert len(list(isomorphisms(arc_puncture, arc_puncture))) == 1

    return {
        "vertices": len(quotient),
        "edges": edge_count(quotient),
        "degree_histogram": dict(sorted(Counter(map(len, quotient)).items())),
        "automorphism_order": len(automorphisms),
        "distinct_open_neighborhoods": len({row for row in quotient}),
        "puncture_neighborhood_separation": {"point": 5, "arc": 5},
        "arc_puncture_1wl_cell_counts": (3, 8, 14, 15),
        "representative_arc_puncture_automorphism_order": 1,
    }


def literal_maps_payload() -> bytes:
    lines = [
        "G_deleted\tH_deleted\tpoint_permutation\tordinary_clone_map",
        "a_1:last\ta_0:last\t(0,1,2,3)\t(q,r)->(pi(q),r)",
        "a_2:last\ta_2:last\t(1,2,0,3)\t(q,r)->(pi(q),r)",
        "a_3:last\ta_3:last\t(1,0,3,2)\t(q,r)->(pi(q),r)",
    ]
    return ("\n".join(lines) + "\n").encode("ascii")


def frozen_payloads(left_parent: Graph, right_parent: Graph) -> Dict[str, bytes]:
    return {
        "parents_t15.g6": graph6(left_parent) + b"\n" + graph6(right_parent) + b"\n",
        "common_card_maps.tsv": literal_maps_payload(),
    }


def checksum_payload(payloads: Dict[str, bytes]) -> bytes:
    lines = [
        f"{hashlib.sha256(payloads[name]).hexdigest()}  {name}"
        for name in sorted(payloads)
    ]
    return ("\n".join(lines) + "\n").encode("ascii")


def write_frozen_data(payloads: Dict[str, bytes]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for name, payload in payloads.items():
        (DATA_DIR / name).write_bytes(payload)
    (DATA_DIR / "SHA256SUMS").write_bytes(checksum_payload(payloads))


def verify_frozen_data(payloads: Dict[str, bytes]) -> Dict[str, str]:
    for name, payload in payloads.items():
        path = DATA_DIR / name
        assert path.read_bytes() == payload, f"frozen data mismatch: {path}"
    expected_checksums = checksum_payload(payloads)
    assert (DATA_DIR / "SHA256SUMS").read_bytes() == expected_checksums
    return {
        name: hashlib.sha256(payload).hexdigest() for name, payload in payloads.items()
    }


def verify(parameter: int, require_labelg: bool, write_data: bool) -> Dict[str, object]:
    if parameter < 1:
        raise ValueError("--t must be a positive integer")
    if write_data and parameter != 15:
        raise ValueError("the frozen release data is defined only for --t 15")
    quotient, labels, number = quotient_graph()
    quotient_facts = verify_quotient_facts(quotient, labels, number)
    left_weights = parent_weights(labels, parameter, mirrored=False)
    right_weights = parent_weights(labels, parameter, mirrored=True)
    left_parent, left_clone_number, _ = blow_up(quotient, left_weights)
    right_parent, right_clone_number, _ = blow_up(quotient, right_weights)

    for parent in (left_parent, right_parent):
        assert len(parent) == 4 * parameter + 18
        assert edge_count(parent) == 24 * parameter + 54
        assert connected(parent)
    assert ordinary_isomorphism(left_parent, right_parent) is None

    literal_specs = (
        (1, 0, (0, 1, 2, 3)),
        (2, 2, (1, 2, 0, 3)),
        (3, 3, (1, 0, 3, 2)),
    )
    for source, target, permutation in literal_specs:
        verify_literal_card_map(
            quotient,
            labels,
            number,
            left_parent,
            right_parent,
            left_clone_number,
            right_clone_number,
            source,
            target,
            permutation,
            left_weights,
            right_weights,
        )

    cards = representative_cards(
        "G", left_parent, left_weights, left_clone_number
    ) + representative_cards("H", right_parent, right_weights, right_clone_number)
    type_of, representatives = classify_cards(cards)
    decks = {"G": Counter(), "H": Counter()}
    provenance: Dict[str, Dict[int, List[Card]]] = {
        "G": defaultdict(list),
        "H": defaultdict(list),
    }
    for card, card_type in zip(cards, type_of):
        decks[card.side][card_type] += card.multiplicity
        provenance[card.side][card_type].append(card)
    parent_order = 4 * parameter + 18
    assert sum(decks["G"].values()) == parent_order
    assert sum(decks["H"].values()) == parent_order
    assert len(decks["G"]) == len(decks["H"]) == 16
    common_types = decks["G"].keys() & decks["H"].keys()
    overlap = sum(
        min(decks["G"][card_type], decks["H"][card_type])
        for card_type in common_types
    )
    assert overlap == 3 * parameter + 6
    assert len(common_types) == 3

    common_provenance = []
    for card_type in common_types:
        left_entries = provenance["G"][card_type]
        right_entries = provenance["H"][card_type]
        assert len(left_entries) == len(right_entries) == 1
        left_label = labels[left_entries[0].quotient_vertex]
        right_label = labels[right_entries[0].quotient_vertex]
        common_provenance.append(
            (
                left_label,
                right_label,
                decks["G"][card_type],
                decks["H"][card_type],
            )
        )
    common_provenance.sort(key=repr)
    assert common_provenance == [
        (("a", 1), ("a", 0), parameter + 1, parameter + 1),
        (("a", 2), ("a", 2), parameter + 2, parameter + 2),
        (("a", 3), ("a", 3), parameter + 3, parameter + 3),
    ]
    assert all(
        labels[card.quotient_vertex][0] == "a"
        for card_type in common_types
        for side in ("G", "H")
        for card in provenance[side][card_type]
    )

    labelg = shutil.which("labelg")
    if require_labelg and labelg is None:
        raise RuntimeError("--require-labelg was given, but labelg is not on PATH")
    labelg_status = "not found; exact stdlib engine used"
    if labelg is not None:
        keys = labelg_keys([card.graph for card in cards], labelg)
        for first in range(len(cards)):
            for second in range(len(cards)):
                assert (keys[first] == keys[second]) == (
                    type_of[first] == type_of[second]
                )
        parent_keys = labelg_keys((left_parent, right_parent), labelg)
        assert parent_keys[0] != parent_keys[1]
        labelg_status = f"cross-check passed ({labelg})"

    checksums: Dict[str, str]
    if parameter == 15:
        payloads = frozen_payloads(left_parent, right_parent)
        if write_data:
            write_frozen_data(payloads)
        checksums = verify_frozen_data(payloads)
    else:
        checksums = {"frozen_data": "not applicable (frozen at t=15 only)"}

    bound = 2 * ((len(left_parent) - 1) // 3)
    real_shorthand = Fraction(2 * (len(left_parent) - 1), 3)
    if parameter == 15:
        assert bound == 50 and overlap > bound
    if parameter == 17:
        assert Fraction(overlap) > real_shorthand
    return {
        "parameter": parameter,
        "quotient": quotient_facts,
        "parent_order": len(left_parent),
        "parent_edges": edge_count(left_parent),
        "parents_isomorphic": False,
        "literal_common_card_maps": len(literal_specs),
        "distinct_card_types_G": len(decks["G"]),
        "distinct_card_types_H": len(decks["H"]),
        "global_card_types": len(representatives),
        "common_card_types": len(common_types),
        "common_provenance": common_provenance,
        "exact_deck_intersection": overlap,
        "integer_claimed_bound": bound,
        "real_valued_shorthand": real_shorthand,
        "violates_integer_bound": overlap > bound,
        "violates_real_shorthand": Fraction(overlap) > real_shorthand,
        "labelg": labelg_status,
        "sha256": checksums,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--t",
        type=int,
        default=15,
        help="positive blow-up parameter (default: 15; frozen data exists at 15)",
    )
    parser.add_argument(
        "--require-labelg",
        action="store_true",
        help="fail unless nauty labelg is available and its cross-check passes",
    )
    parser.add_argument(
        "--write-data",
        action="store_true",
        help="regenerate the frozen graph6, map, and checksum data",
    )
    arguments = parser.parse_args()
    result = verify(arguments.t, arguments.require_labelg, arguments.write_data)
    print(f"BBF counterexample verification at t={arguments.t}: PASS")
    for name, value in result.items():
        print(f"{name}: {value}")


if __name__ == "__main__":
    main()
