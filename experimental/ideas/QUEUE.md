# Idea queue for the hourly batches (take from the top; move each into a batch file when registered)

## From Watson (1986), "Univariate detrending methods with stochastic trends", JME 18 (uploaded by the user)
W1. Edge as an unobserved component. Model each rule's per-observation result as a local level: x_t = mu_t + e_t,
    mu_t = mu_{t-1} + u_t (Watson's random-walk trend plus a stationary residual). Estimate q = var(u) / var(e) by maximum
    likelihood on S1+S2, run the Kalman filter, and predict S3's d from the filtered level at the end of S2. Contest it
    against P3's k x d_is (k 0.44) on P3's 39 instances, same score and bar. Thesis: the optimal real-time estimate of a
    decaying edge is a filter, not a fixed discount; q measures how much of the edge is permanent.
W2. Filtered prediction-market price. Treat a Kalshi bucket's hourly mid as level + transitory noise (bid-ask bounce,
    thin books). Kalman-filter each bucket's mid over the week before the decision and score the filtered favourite
    probability at D-48h against the raw mid (Brier, paired over meetings). Thesis: the filter strips microstructure
    noise; a market whose price already is the efficient level gains nothing.
Watson's warning (page 50) also applies to our own carry-over estimates: equal short-run fit can hide very different
long-run persistence, so k and A1 should be re-estimated as forward data arrives, not treated as settled.

## New markets that reuse our data (user's question, 2026-12-15). Kalshi series confirmed live via /series.
Each samples the strike nearest the money once a day over recent months (shared rate budget ~1-5 requests a minute).
X1. S&P 500 daily ladders (KXINX / INXU) against a lognormal on VIX1D (implied by the deep SPX options market, not the
    spot model of non-member #7). Brier against the book at close - 2 h; depth-gate thesis.
X2. Calendar drifts inside Kalshi's daily S&P books: on pre-holiday, turn-of-month and post-overnight days, does the book
    under-price the drift our ETF rules measure? Score the up/down contracts (INXZ) on those days against the rest.
X3. Variance premium in range markets: WTI (WTI, WTIW) and S&P range buckets; do the outer buckets settle less often than
    priced, as options tails do? Buy NO on outer buckets, taker fee, clustered by day.
X4. Month-end Treasury rally in Kalshi 10Y markets (KXTNOTEW, KX10YRDIRHM): is the month-end yield drop priced?
X5. Fed level ladders (KXFED) and cut counts (KXRATECUTCOUNT): the gated central-bank rule replicated on new contracts.
X6. Gold vs silver daily (KXGOLDVSSILVERD) against a model built on GVZ and the futures.

## Found in batch 3 (opposite of the registered direction, so not a pass)
Q1. IEF's month-end gain is WEAKER at quarter ends (-12.6 bp, t -2.72 against the other month ends). Test the reversed
    claim out of sample on the other bond funds (TLT, AGG, MBB), not on IEF, which suggested it.

## Taken
Q1 -> batch 4 (4.1).

## Found in batch 5
X7. Pre-FOMC dollar weakness (5.4c) on Kalshi's daily EUR/USD markets: buy the "EUR/USD above strike" side nearest the
    money at the day-before close of each FOMC decision; score against the book with taker fees, small keyless sample.
X7 -> batch 7 (7.1), X4 -> batch 7 (7.2). X2 dropped (too little power). X6 still open.
