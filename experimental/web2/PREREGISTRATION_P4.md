# P4: do families matter, or only estimating the discount? (written 2026-12-15, before scoring)

T1 (P3) showed an estimated discount beats the flat 0.31. T5 asks whether the family split adds anything over one
discount estimated from all instances together.

- Same instances, thirds, selection and estimation step as P3's T1, except: k_global = clip(beta, 0, 1) with beta
  estimated on all S1-selected instances pooled across both families.
- Predicted d3 = k_global x d(S1+S2) (single) against k_f x d(S1+S2) (family, P3's numbers).
- Score, bootstrap and bar as P3 T1, ratio MSE(family) / MSE(single). ADOPT families if the ratio < 1 and its 95th
  percentile < 1; REJECT if >= 1; else FORWARD (then the simpler single discount is used).
