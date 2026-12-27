# Ideas program 7 (what analysts knew at the time): summary (closed 2026-12-27)

17 tests in 3 batches on analyst forecasts, company financial statements (batch 3, added at the user's request), sales forecasts, the Zacks rank and earnings surprises as they stood each week from October 2017 to October 2026: about 2,000
companies a month and 52,000 earnings events, companies that later vanished included. **None passed. BH at q 0.10 keeps 0 within the program** (46 of 247 jointly).

- Following forecast changes earned the right sign in 2022-26 (+41 to +80 bp a month, top minus bottom tenth) and nothing reliable in 2018-21. The long side, which is all a small
  account can hold, beat SPY by 17 bp a month at best (t 0.40).
- The Zacks rank did not separate winners from losers (+16, then -47 bp).
- Drift after earnings surprises was +117 bp over 60 sessions in 2023-26 (t 0.93) and -304 in 2020-22.
- Sales forecasts, analyst agreement and the newest forecast add nothing once momentum, reversal, volatility and size are held equal.

- Financial statements (cheap, profitable, buying back shares, slow growth, cash behind earnings, and all together): seven tests, none passed. Most have the right sign in both eras; slow asset growth is
  closest (+78 bp a month worst to best since 2022, t 1.90; +24 before). The best tenth does not beat SPY by a provable margin on any of them.

Reading: these are the best documented effects in stock markets, tested on clean data, and what remains is too small and unsteady to trade. That agrees with studies that
find them gone after 2000 in all but the smallest stocks, which trade under this universe's $2 million a day floor. Power is limited: nine years with 2020-21 inside.
For Mandel: this answers T-396 (forecast revisions) in a wider universe than the S&P 500, and speaks to T-338 (drift) for 2020-2026 only. Its own pass lines were not run.

Data worth keeping: DoltHub post-no-preference/earnings (CC BY-SA 4.0), exported by table. It gives fiscal period ends and no publication dates, so statements were used only 90 to 120 days after the period end.

## All tests
| id | idea | A / B / C (mean, t, n) | p (A) | three-part bar | BH (program 7) |
|---|---|---|---|---|---|
| 1.1 | one-month forecast revision, top minus bottom tenth (bp a month; A 2022-26, B 2018-21, C long side minus universe, net) | A +40.66 t +1.31 n 58; B +34.09 t +0.61 n 49; C +17.02 t +0.79 n 107 | 0.095 | fail |  |
| 1.2 | three-month forecast revision, top minus bottom tenth (bp a month; A 2022-26, B 2018-21, C long side minus universe, net) | A +79.91 t +1.80 n 58; B +0.12 t +0.00 n 47; C +39.47 t +1.66 n 105 | 0.036 | fail |  |
| 1.3 | Zacks Strong Buy minus Strong Sell (bp a month; A 2022-26, B 2018-21, C long side minus universe, net) | A +15.65 t +0.32 n 58; B -46.64 t -0.77 n 50; C -0.41 t -0.02 n 108 | 0.373 | fail |  |
| 1.4 | earnings surprise, top minus bottom tenth (bp over 60 sessions; A 2023-26, B 2020-22, C long side minus universe, net) | A +116.62 t +0.93 n 45; B -304.12 t -0.92 n 35; C +29.70 t +0.39 n 80 | 0.176 | fail |  |
| 1.5 | earnings surprise confirmed by the price reaction, both top third minus both bottom third (bp over 60 sessions; A 2023-26, B 2020-22, C long side minus universe, net) | A +123.59 t +2.11 n 44; B -76.34 t -0.53 n 35; C -32.30 t -0.59 n 80 | 0.017 | fail |  |
| 2.1 | three-month revision of the earnings forecast (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net) | A +50.13 t +1.48 n 58; B +8.79 t +0.17 n 42; C +30.26 t +1.26 n 100 | 0.070 | fail |  |
| 2.2 | three-month revision of the sales forecast (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net) | A +5.18 t +0.19 n 58; B -4.41 t -0.16 n 42; C +11.86 t +0.49 n 100 | 0.426 | fail |  |
| 2.3 | analyst agreement (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net) | A -3.69 t -0.09 n 58; B -19.30 t -0.35 n 42; C -22.68 t -0.80 n 100 | 0.536 | fail |  |
| 2.4 | newest forecast ahead of the average (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net) | A +23.92 t +1.45 n 58; B -12.16 t -0.73 n 42; C -23.83 t -0.83 n 100 | 0.074 | fail |  |
| 2.5 | all four together (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net) | A +35.59 t +1.00 n 58; B -8.96 t -0.22 n 42; C +1.75 t +0.11 n 100 | 0.159 | fail |  |
| 3.1 | cheap (operating income to enterprise value) (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net) | A +60.75 t +0.95 n 58; B -126.35 t -1.31 n 42; C +2.03 t +0.07 n 100 | 0.171 | fail |  |
| 3.2 | profitable (gross profit to assets) (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net) | A -23.93 t -0.31 n 58; B +172.28 t +2.52 n 42; C +2.30 t +0.10 n 100 | 0.621 | fail |  |
| 3.3 | cheap and profitable (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net) | A +23.74 t +0.35 n 58; B +36.91 t +0.71 n 42; C -6.44 t -0.28 n 100 | 0.362 | fail |  |
| 3.4 | buying back shares (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net) | A +54.27 t +1.01 n 58; B +34.51 t +0.41 n 42; C +30.80 t +1.27 n 100 | 0.156 | fail |  |
| 3.5 | slow asset growth (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net) | A +77.56 t +1.90 n 58; B +24.04 t +0.32 n 42; C +57.61 t +1.43 n 100 | 0.029 | fail |  |
| 3.6 | cash behind the earnings (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net) | A +31.85 t +0.75 n 58; B +64.92 t +1.21 n 42; C +48.96 t +1.41 n 100 | 0.226 | fail |  |
| 3.7 | all five measures together (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net) | A +58.69 t +0.88 n 58; B +54.37 t +0.72 n 42; C +4.78 t +0.22 n 100 | 0.190 | fail |  |
