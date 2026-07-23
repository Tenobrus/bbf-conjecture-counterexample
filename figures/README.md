# Exact figures

`make_figures.py` constructs all three SVGs directly from the quotient rules and
asserts the edge counts, degree sequence, all six parity-matching edges, and
the three residual weight transports before writing anything.

Run from this directory:

```sh
python3 -B build_figures.py
python3 -B verify_figures.py
```

The builder uses `rsvg-convert` when available and otherwise falls back to
macOS `sips`.  The SVG files are the exact, auditable vector originals.  The
PNG files are high-resolution sharing assets:

- `full_counterexample.png`: 3840 by 2160 pixels; every vertex and edge of
  both concrete 78-vertex parents is drawn;
- `quotient_graph.png`: 3600 by 2400 pixels;
- `parity_release.png`: 3840 by 2160 pixels.

The independent validator parses the data attributes embedded in the SVGs
and reconstructs the expected edge sets rather than trusting their visual
appearance. For the full-pair image it separately confirms 78 vertices and
414 edges in each panel.
