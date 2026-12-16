# Combining forecasts: weights between models, data and the market price (literature survey)

- **Authors / kind:** survey of the forecast combination, extremizing, opinion pool, online learning, calibration and LLM forecasting literatures. Lead sources: Satopaa-Pemantle-Ungar (information diversity); Baron et al. (two reasons to extremize); Yushkov (prospective Polymarket tennis test, 2026); Arora-Hazan-Kale (multiplicative weights); ForecastBench; TimeSeek; the Kalshi mention-market mixture paper; Hubacek-Sir (decorrelation from the market).
- **Links:** https://arxiv.org/abs/1406.2148 · https://arxiv.org/abs/2612.08019 · https://theoryofcomputing.org/articles/v008a006/v008a006.pdf · https://arxiv.org/html/2409.19839v5 · https://arxiv.org/html/2604.04220v1 · https://arxiv.org/html/2602.21229v1
- **Coverage confidence:** 0.40 (8 of 20 cited sources opened in full; 5 at abstract level; 5 from search snippets; 2 not opened: the Atanasov et al. INFORMS page returned 403 and the FutureEval summer 2026 post returned 429).
- **Date researched:** 2026-12-15. **How much was read:** full text of Satopaa-Pemantle-Ungar (GJP application and discussion read closely), Baron et al. (introduction and the expert section), Yushkov (abstract, regression specification, calibration and AUC results), Arora-Hazan-Kale (Theorem 2.1), ForecastBench v5 (first 100k characters), TimeSeek, the mention-market paper, Hubacek-Sir (theory sections only; the empirical section was past the fetch limit). Abstracts or snippets for the rest. Mandel's own results from pointless-repo CLAUDE.md and docs/EDGE_VERDICT_2026-09-23.md.
- **Selected because:** the user's thesis is that the right inputs with the right weights predict outcomes. Mandel already runs a weight estimate on every reference study (the regression of outcome minus market on model minus market). This lane asks what the literature says about learning such weights, and which methods can be tested on Mandel's resolved datasets.

## What it says

- **The forecast combination puzzle.** Simple combinations, often equal weights, keep beating estimated weights. Smith and Wallis (2009) put it down to finite-sample error in the combining weights (abstract). Claeskens et al. (2016) show that estimated weights are random, so the combination is biased with larger variance (snippet). The Bates-Granger idea of optimal weights is right in theory and costly in small samples.
- **Mandel's regression is already a linear pool.** Regressing (outcome - p) on (m - p) gives outcome = (1 - beta) p + beta m: a linear pool whose weights sum to one. Yushkov (2026) proves the price-controlled edge regression equals the horse race of model and price. Regressing an outcome on the edge without the price is omitted-variable bias, because the edge contains minus the price. Mandel's form is the safe one.
- **Linear pools are uncalibrated.** Ranjan and Gneiting (2010): a non-trivial weighted average of distinct calibrated forecasts is itself uncalibrated; they propose a beta-transformed linear pool (snippet). This argues for a logit pool or a recalibrated pool over a plain linear pool.
- **Extremizing depends on information overlap.** Baron et al. use t(p) = p^a / (p^a + (1-p)^a). Averages are too moderate because the probability scale is compressed at the ends and because pooling dispersed evidence should raise confidence. Optimal a can fall below 1 when inputs are already too extreme. Satopaa, Pemantle and Ungar model forecasters with partly overlapping information. Extremizing should grow as overlap falls. Superforecaster teams with shared information need little or none. On 44 GJP superforecasters and 123 events the Brier scores were: mean 0.132, log opinion pool 0.128, probit pool 0.128, their revealed aggregator 0.123.
- **Online learning gives a guarantee, but a loose one.** Arora-Hazan-Kale Theorem 2.1: multiplicative weights loses at most eta times the absolute losses plus ln(n)/eta to the best expert over T rounds (costs in [-1, 1], eta <= 1/2). With the best eta the per-round regret bound is about 2 sqrt(ln n / T). For three sources over 3,000 games that is about 0.04, roughly 80 times the 0.0005 Brier gap of Mandel's nearest miss. The bound cannot tell Mandel's sources apart. Any pass would come from data, not from the theorem.
- **Calibration layers fix scale, not ranking.** Yushkov's Polymarket tennis study (5,498 resolved observations, April to June 2026): the market was calibrated (ECE 0.0088). Live ML ensembles were not. Platt recalibration cut model ECE to market scale (slope about 0.39) but left AUC unchanged, and the models still ranked worse (first-scan AUC 0.638 and 0.627 against the market's 0.738 and 0.739). None of the thirty horizon-by-edge cells earned a gross return with a confidence interval clear of zero (verifier correction: the paper says "significantly above zero", not "above zero"). Venn-Abers and conformal calibrators (Vovk-Petej, snippet) give distribution-free calibration. They face the same limit: calibration cannot add discrimination.
- **Decorrelation from the market.** Hubacek and Sir (theory read) argue that profit depends on the model's partial correlation with the market given the truth, not on accuracy. A worse but decorrelated model can profit. Their spread-free theory and NBA bookmaker setting differ from a calibrated exchange with a taker fee.
- **LLM forecasts against crowds and markets.** ForecastBench (200 human-set questions): superforecaster median Brier 0.096, public median 0.121, best LLM 0.122. That LLM was given the crowd forecast. On market questions the best LLM scored 0.107 with the crowd value and 0.133 without it, against superforecasters' 0.074. TimeSeek (150 Kalshi binaries, 10 LLMs): no model beat the market pooled (best Brier skill -0.068). Models did beat it at Open+1 (best +0.167) and on toss-ups (market within 0.10 of 50%, listed n = 129; best +0.301), and all trailed by close (below -0.7). The authors call these descriptive point estimates without confidence intervals (verifier addition). KalshiBench (abstract): all five frontier models were overconfident, best ECE 0.120. Metaculus Q2 2025 (snippet): the bot team trailed the pros at -20.03 (95% CI -28.63 to -11.41). Halawi et al. (Mandel's A5): system 0.179 against crowd 0.149; system plus crowd 0.146.
- **LLM plus market.** The Kalshi mention-market paper (856 earnings-call markets): market 0.1402 (Table 1; the paper's Section 4.2 gives 0.1441 for the same baseline), MCP 0.1470, 0.7 market + 0.3 MCP 0.1392. Verifier correction: 0.1470 is not an LLM alone; the MCP model is itself given the market probability. Without market input the best configuration scores 0.1991. The market price is the last Kalshi YES price 7 days before each call. The weight was chosen on a held-out split, with a plateau from 0.6 to 0.8. No significance test and no trading result are reported, and the mixture's ECE (0.0666) is slightly worse than the market's (0.0651). Schoenegger et al. (abstract): a 12-LLM crowd matched 925 humans on 31 questions. Averaging human and machine beat letting the model see the human median. Small gains, consistent across studies, and only when the market dominates the mix.
- **Aggregated polls versus markets.** Atanasov et al. (snippet, page not opened): markets beat simple poll means. Polls aggregated with temporal decay, performance weights and recalibration beat markets, most at the start of long questions.

## Evidence quality

**Rating: mixed.** The combination puzzle, the pooling theory and the regret bound are rigorous and widely replicated. The extremizing evidence is strong on geopolitical poll data but has no market-price replication. The LLM-versus-market evidence is recent, small (150 to 856 markets), from single groups, and mostly unreplicated. Gains from pooling a model with the market are 0.001 to 0.003 Brier, the same size as Mandel's own near misses. Hubacek-Sir's empirical section was not read.

## What Mandel adopts

- **fed-bucket-futures-logit-pool-forward-record:** extends the one confirmed edge to the full bucket distribution as a gap rule, equal logit weights, no fitted parameter, records only. It does not lower the 0.90 threshold.
- **dk-live-line-logit-pool-pmus-t15:** scores a walk-forward logit pool of the live DraftKings line and the Polymarket US mid on the book-lines forward record. Secondary to the user's pre-registered bar, never a replacement.
- **frozen-beta-shrinkage-kalshi-index-ladders:** checks whether Result 22's beta of +0.14 survives on fresh settlements with the weight frozen, as a maker-side input only.
- **equal-vs-fitted-weight-learning-curve:** measures, on Mandel's own archives, the training size at which fitted weights start to beat equal weights. This sets the minimum n for any weight-learning layer.
- **logit-vs-linear-pool-deribit-pm-digitals:** tests pooling form where both sources carry information (weights split 0.41/0.59 at 1h).
- **llm-child-market-shrinkage-alpha08-kalshi:** shrinkage toward the market with a fixed 0.8 market weight for child LLM forecasts.
- **llm-early-life-tossup-kalshi-selective:** child LLM forecasts only in the regime where TimeSeek and Halawi found them competitive, scored as CLV.
- **hedge-weights-pmus-kalshi-dk-sports:** a Hedge pool over three price sources, with the honest note that its regret bound is far looser than the gaps.
- **venn-abers-elo-then-pool-pm-tennis:** checks Yushkov's warning on Mandel's own tennis Elo before any calibration layer is built.
- **decorrelated-mlb-model-vs-kalshi:** Hubacek-Sir's training objective on the Result 2 data.
- **extremized-two-venue-average-kalshi-pm:** a direct test of Satopaa's overlap prediction on Result 10's paired games.

## What Mandel holds loosely or rejects

- Fitting weights on hundreds of events. Mandel's Brier gaps (0.0005 to 0.006) are far below the estimation noise at that n. Equal or frozen weights come first.
- Extremizing a single market price. That is the longshot and favourite question again (T-02 not supported, T-378 not supported), and Yushkov found the tennis market calibrated.
- LLM forecasts as a standalone edge. Every benchmark read has the market or the pros ahead overall (T-15 and T-25 remain blocked until a ledger exists).
- Regret guarantees as evidence. They bound the worst case; at Mandel's n they are silent.
- Recalibration as a route to profit. It fixes scale, not ranking, and it cannot create a positive pool weight on its own.
- The uncontrolled edge regression. Any study that regresses outcomes on edge without the price is reporting omitted-variable bias.

## Design implications

- Report every reference study as a pool: the walk-forward weight on the reference, its interval, and the pooled Brier against the market. Mandel's residual beta already is that weight.
- Use the logit pool as the default form, with the linear pool as a check. Pool before any extremizing, and extremize only when the sources plausibly hold different information.
- Freeze weights from one dataset and test them on fresh data, rather than refitting on the test window.
- Fix a minimum training n for learned weights from the learning-curve test, and fall back to equal weights or market-only below it.
- Child LLM forecasts are ledgered with a timestamp and no price in the prompt, then pooled after the fact with a fixed small weight.
- Track AUC beside Brier and ECE for every model, since calibration layers can hide a ranking deficit.

## Sources used

- Satopaa, Pemantle, Ungar 2014, arXiv 1406.2148 (full).
- Baron, Mellers, Tetlock, Stone, Ungar 2014, Decision Analysis 11(2) (full, Wharton PDF).
- Yushkov 2026, arXiv 2612.08019 (full).
- Arora, Hazan, Kale 2012, Theory of Computing 8 (full, Theorem 2.1).
- Karger et al., ForecastBench, arXiv 2409.19839v5 (full, first 100k characters).
- Lee, Mostafa, Shastri 2026, TimeSeek, arXiv 2604.04220 (full).
- Kalshi mention markets and LLM mixture, arXiv 2602.21229 (full).
- Hubacek and Sir 2023, Beating the market with a bad predictive model, arXiv 2010.12508 (full for theory; empirical section not read).
- Nel 2025, KalshiBench, arXiv 2512.16030 (abstract).
- Smith and Wallis 2009, Oxford Bulletin (abstract).
- Wang, Hyndman, Li, Kang 2022, arXiv 2205.04216 (abstract).
- Schoenegger et al. 2024, arXiv 2402.19379 (abstract).
- Kaunitz, Zhong, Kreiner 2017, arXiv 1710.02824 (abstract; bookmaker consensus, closest to Mandel's soccer non-member).
- Claeskens, Magnus, Vasnev, Wang 2016, IJF (snippet).
- Ranjan and Gneiting 2010, JRSS B (snippet).
- Hubacek, Sourek, Zelezny 2019, IJF (snippet).
- Vovk and Petej, Venn-Abers predictors, arXiv 1211.0025 (snippet).
- Metaculus Q2 2025 AI benchmark results, EA Forum (snippet).
- Atanasov et al. 2017, Management Science (not opened, 403); FutureEval summer 2026 results (not opened, 429).
- Mandel and repo: pointless-repo CLAUDE.md; docs/EDGE_VERDICT_2026-09-23.md (Results 2, 8, 9, 10, 22, 26); docs/CRYPTO_DERIBIT_VS_POLYMARKET_2026-09-29.md; mandel/knowledge/adjacent/A5-halawi-llm-forecasting.md; theories T-02, T-14, T-15, T-25, T-378, T-409.

## Verifier notes (2026-12-16)

- **Fed futures pool, dropped.** Diercks, Katz and Wright (FEDS 2026-010, opened in full by the verifier) find the Kalshi median and mode had a perfect record on the day before each FOMC meeting since 2022. That is a statistically significant improvement over the fed funds futures forecast (Table 3, Diebold-Mariano), and Kalshi's Fed ladder trades over a million contracts on several strikes. On Kalshi, a futures-implied input to a pool 1-7 days out adds noise rather than information, and the thin-crowd property is absent. The member stays T-742's forward record.
- **Hedge pool, extremized two-venue average, Venn-Abers Elo and decorrelated MLB model, dropped.** The Hedge pool is dominated by the DraftKings pool on the same data; Kalshi adds little pre-game (PMUS_KALSHI_RESULT: pre-game beta +0.007). The extremized average extremizes one calibrated price twice (Result 10; T-02, T-378). A monotone recalibration cannot add the ranking that Result 9 and Yushkov show is missing. The MLB model's features carry no information beyond the price (Result 2, beta +0.065, t 0.2), and 150 bets cannot settle a PnL claim.
- **Kept with fixes:** the DraftKings logit pool (fixed equal weight as the primary, and the n raised for power), frozen-beta shrinkage on the index ladders (the frozen pool's Brier scored as well as the slope), logit vs linear pool on the digitals (fresh prints only, clustered by event), the learning curve (market-only as the baseline), LLM shrinkage (n raised; the 0.1470 figure corrected above) and early-life toss-ups (two-sided books only).
