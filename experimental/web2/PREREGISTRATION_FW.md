# Forward-evidence update of the v2.2 link weights (registered 2026-12-21, before any count entered a weight)

Asked for by Mandel's peer brief of 2026-12-21 and approved by the user the same day. Source: Mandel's
mandel/state/tracker/grades.json on claude/mandel-genesis (read with git, never written). Script: fw_update.py.

Frozen: the v2.2 formula (build_v22.py), k = 0.4406, its se, N0 = 30, f_rep, the depth gate and the maker rule. Nothing
is refitted on forward rows. graph_v22.json is not edited; the nightly output is graph_fw.json plus one appended row a
night in forward/fw_weights.jsonl.

Rule, per link:
1. Arms: every grades.json arm that lists the link. n_fw = the largest n_now among them (arms on one link share days,
   so counts are not added).
2. A count alone is not evidence of size or sign. The weight moves only when the arm gives a forward effect in a
   structured field: `t_fw` (then d_fw = t_fw / sqrt(n_now)) or `d_fw` directly. Prose in `status` is not parsed.
   With no structured effect the link keeps its v2.2 weight and the row says "count only".
3. With an effect: w_fw = f_rep x (n0 k d_is + n_fw d_fw) / (n0 + n_fw), n0 as in v2.2 (d_is missing: d_fw n_fw /
   (n_fw + N0)); the depth gate applies as before. If several arms give an effect, the one with the largest n_now is
   used. The link's own earlier forward evidence in graph_v2.json is replaced only by an arm with at least as many
   observations.
4. Ready flag: as v2.2, plus not ready when t_fw <= -2 or when any mapped arm has grade F (failed its registered read).
5. Report to Mandel every link with |w_fw - w_v22| > 0.02, and every ready flag that flips. Report nothing otherwise.
6. This is bookkeeping of forward evidence, not a test: it adds no row to any BH family and funds nothing.

## Amendment A1 (2026-12-21, written before any structured effect entered a weight; the rule above is unchanged)
Mandel's grades.json now carries `t_fw` with its own observation count `n_fw_obs` (for T-559: one observation per exit
day, not per session). A t-statistic must be unwound with the n it was computed on, so: when an arm gives `n_fw_obs`,
that number, not `n_now`, is the n in d_fw = t_fw / sqrt(n) and in the weight formula, and it is the number compared
with the link's earlier forward count in rule 3. Arms without `n_fw_obs` use `n_now` as registered. `mean_bp_fw` is
recorded and not used.
