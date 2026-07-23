# Frozen data

`parents_t15.g6` contains two graph6 records, one per line:

1. `G_15`, with growing-fibre sizes `(15,16,17,18)` at
   `(a_0,a_1,a_2,a_3)`;
2. `H_15`, with sizes `(16,15,17,18)` at those positions.

Both graphs have 78 vertices and 414 edges.  The ordering inside each graph6
record is the deterministic clone ordering used by
`../code/verify_counterexample.py`.

`common_card_maps.tsv` records the three literal common-card maps.  In its
last column, `pi(a_i)=a_pi(i)`, `pi(b_ij)=b_{pi(i),pi(j)}`, and clone index `r`
is retained.

`SHA256SUMS` covers both derived-data files.  Verify it with:

```sh
cd data
shasum -a 256 -c SHA256SUMS
```

The verifier compares these files byte-for-byte with freshly constructed
data on every default `t=15` run.  Pass `--write-data` to regenerate them.

