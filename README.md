# BBF common-card counterexample

This packet gives an explicit infinite family of counterexamples to the
Bowler--Brown--Fenner common-card conjecture.  The main note is
[`bbf_counterexample.pdf`](bbf_counterexample.pdf); its LaTeX source, exact
figures, frozen graph data, and a standalone verifier are included alongside
it.

For every integer `t >= 1`, the construction produces connected,
nonisomorphic graphs `G_t,H_t` with

```text
|V(G_t)| = |V(H_t)| = 4t + 18,
b(G_t,H_t) = 3t + 6.
```

At `t=15`, the parents have 78 vertices and 51 common cards, whereas the BBF
bound is `2 floor(77/3) = 50`.  At `t=17`, the overlap is 57 on 86 vertices,
which also exceeds the frequently used real-valued shorthand
`2(n-1)/3 = 170/3`.

This disproves the BBF quantitative partial-deck conjecture.  It is not a
counterexample to the Reconstruction Conjecture: the 78-vertex parents share
51 cards, not their complete 78-card decks.

## Fast verification

The verifier uses only the Python 3 standard library for its exact internal
checks:

```sh
python3 -B code/verify_counterexample.py --t 15
python3 -B code/verify_counterexample.py --t 17
```

For an independent canonical-label cross-check, install nauty so that
`labelg` is on `PATH`, then run:

```sh
python3 -B code/verify_counterexample.py --t 15 --require-labelg
python3 -B code/verify_counterexample.py --t 17 --require-labelg
```

`make audit` first checks the shipped packet manifest, without rebuilding or
rewriting anything, and then runs the verifier, exact figure audit,
frozen-data checksums, and nauty cross-check.

## Contents

- `bbf_counterexample.pdf` and `.tex`: self-contained mathematical note.
- `figures/full_counterexample.png`: literal side-by-side drawing of all 78
  vertices and 414 edges in each concrete parent.
- `figures/parity_release.png`: talk-ready overview of the mechanism.
- `figures/quotient_graph.png`: exact labeled 16-vertex quotient.
- `figures/*.svg`: auditable vector originals generated from the graph rules.
- `code/verify_counterexample.py`: standalone construction and full-deck
  classifier.
- `data/parents_t15.g6`: the concrete 78-vertex parents in graph6 format.
- `data/common_card_maps.tsv`: three literal common-card transports.
- `SHA256SUMS`: integrity manifest for the distributable source files and
  artifacts.

## The counterexample in one image

The figure below is literal: one dot per vertex and one stroke per edge. Its
geometric placement is illustrative, but the SVG contains and validates the
complete adjacency of both 78-vertex parents.

![The full 78-vertex counterexample](figures/full_counterexample.png)

For a less dense explanation of why the pair works, see
`figures/parity_release.png`.

## Rebuilding the packet

The checked-in PDF and images can be read without any build tools.  To
rebuild them, install:

- Python 3;
- Tectonic for the LaTeX paper;
- librsvg (`rsvg-convert`) for portable SVG-to-PDF/PNG rendering, or use the
  built-in `sips` fallback on macOS;
- nauty (`labelg`) for the independent canonical-label audit.

Then run:

```sh
make check-release
make figures
make paper
make manifest
make audit
make archive
```

Run `make check-release` before rebuilding if the goal is to audit a received
packet.  `make manifest` and `make archive` are maintainer operations that
intentionally record freshly rebuilt bytes.  The last command creates
`bbf-disproof-packet.zip` and its SHA-256 checksum.

The released PDF and figure derivatives were built on macOS with Python
3.14.6, Tectonic 0.16.9, librsvg 2.62.3, and nauty 2.9.3.  The canonical
figure-rendering path is librsvg.  A different installed font fallback can
change rendered bytes without changing the SVG's embedded combinatorial
data; `verify_figures.py` audits that data directly.
