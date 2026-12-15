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
