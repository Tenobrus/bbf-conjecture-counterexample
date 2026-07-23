# Verification summary

At parameter `t=15`, the standalone verifier constructs two connected,
nonisomorphic graphs `G_15,H_15` with 78 vertices and 414 edges.  Their
ordinary vertex-deletion decks have 16 distinct types each and exactly three
types in common:

| deletion in `G_15` | deletion in `H_15` | multiplicity |
|---|---|---:|
| `a_1` | `a_0` | 16 |
| `a_2` | `a_2` | 17 |
| `a_3` | `a_3` | 18 |

Thus the exact multiset intersection is

\[
b(G_{15},H_{15})=16+17+18=51
>2\left\lfloor\frac{78-1}{3}\right\rfloor=50.
\]

The same code accepts every positive `t` and verifies the exact formula
`b(G_t,H_t)=3t+6`.  In particular, at `t=17` it produces order 86 and overlap
57, which exceeds both the integer bound 56 and the real-valued shorthand
`2(86-1)/3=170/3`.

The verifier's internal isomorphism engine compresses only maximal ordinary
false-twin classes, an isomorphism-invariant operation, and then runs an exact
colored backtracking search on the resulting quotient.  When nauty `labelg`
is available, canonical labels of all actual expanded ordinary card
representatives are checked against the internal classification.

