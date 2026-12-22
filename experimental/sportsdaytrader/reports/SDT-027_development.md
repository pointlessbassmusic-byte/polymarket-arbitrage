# SDT-027 development fit, 2026-12-22 (no verdict)

One fit, as registered. 80 of the 158 settled recorded matches qualify (first seen within two games, two-sided quote
no wider than 6c at the start and at a completed game), 920 snapshots. The 6c limit is in the code and was not
written in the registration.

| number | coefficient | reading |
|---|---|---|
| slope | 1.288 | the price was too timid: favourites won more often than quoted |
| serve | +0.113 | winning more on serve than the opponent helps, a little beyond the price |
| clutch | -0.129 | break-point success did not carry forward |
| drift | -0.210 | moves since the start partly came back |
| next | -0.011 | who serves next: nothing |

Log-loss gain over the price: +0.0169 in sample (t 1.94), +0.0113 on left-out tenths (t 1.18). Trades on left-out
tenths: 41, return -0.6% a dollar, t -0.08. So: a hint that the model is a better forecast, no sign that it makes money
after the spread and fee. Coefficients are frozen in `harness/serve_model.json`; matches starting after the push count.
