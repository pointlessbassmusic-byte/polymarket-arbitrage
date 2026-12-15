# Batch 3 (written before scoring)

3.1 (W1, Watson 1986) Edge as an unobserved component. P3's 39 selected instances. On z = x / sd(S1+S2), fit a local
    level (z_t = mu_t + e_t, mu_t = mu_{t-1} + u_t) by maximum likelihood over q = var(u)/var(e) on a grid of 40 values
    (1e-8 to 1e-1, log spaced), on S1+S2. Predicted d3 = filtered mu at the end of S2. Contest against 0.44 x d_is
    (P4's single k), n3-weighted MSE against realised d(S3), 2,000 instance bootstraps of the ratio. Own bar: ratio < 1
    and 95th percentile < 1. p = share of bootstrap ratios >= 1.
3.2 (W2, Watson 1986) Filtered market price. Kalshi central-bank meetings by date. Favourite = highest mid at D-48h; its
    hourly mids from the window start to D-48h on the logit scale, local level filter, one q fitted by maximum likelihood
    on the first half of meetings, applied to the second half. Score Brier(filtered) - Brier(raw mid) per meeting in the
    second half. Own bar: mean < 0 with t <= -2.
3.3 Quarter-end Treasury extension (variation of T-574, new thesis: index duration extension is largest at quarter ends).
    IEF's last-session close-to-close return: quarter-end months minus other months, 2002-2026. Welch t; own bar t >= 2.
3.4 Treasuries before holidays (T-349's thesis moved to bonds: pre-holiday flight to safety). TLT's close-to-close return
    on the last session before a weekday holiday minus all other sessions. Welch t; own bar t >= 2.
3.5 Gold around the turn of the month (published turn-of-month effect, not yet tested on gold here). GLD's
    close-to-close return on days -4..+3 minus all other days. Welch t; own bar t >= 2.
Registry check: quarter-end only on IWM (T-346, T-439); no bond pre-holiday, no gold turn of month; Kalman only for pairs (T-323).
