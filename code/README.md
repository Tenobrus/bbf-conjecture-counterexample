# Verification code

`verify_counterexample.py` is a standalone verifier for the graph pair.  It
uses only the Python standard library.  If nauty `labelg` is on `PATH`, the
script also canonicalizes every expanded ordinary card representative and
checks that nauty's equivalence classes agree with the internal exact
isomorphism engine.

From any working directory, run:

```sh
python3 /path/to/bbf-disproof/code/verify_counterexample.py
```

The default is the frozen `t=15` pair on 78 vertices.  Useful variants are:

```sh
# Require the independent nauty cross-check.
python3 code/verify_counterexample.py --require-labelg

# Check the 86-vertex member, which also exceeds 2(n-1)/3 as a real number.
python3 code/verify_counterexample.py --t 17

# Recreate the frozen t=15 data and its SHA-256 manifest.
python3 code/verify_counterexample.py --write-data
```

For each parameter the verifier constructs both parents from the 16-vertex
quotient, checks the quotient and automorphism facts, proves the parents
nonisomorphic using an exact graph-isomorphism search, validates the three
explicit clone-level card maps, and computes the complete deck multiset
intersection.  Vertices in one blow-up fibre are interchangeable, so one
ordinary deletion representative is constructed per fibre and entered into
the deck with the full fibre multiplicity.

