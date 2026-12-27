# daytrader program 43: quiet 8% falls in non-index stocks (DT-43, Mandel's T-1128)

Written 2026-12-27, before any of these returns was computed. The rule is Mandel's and frozen; no
other threshold is tried. On S&P 500 members Mandel's T-1125 gave +1.29% net over five sessions
(t 2.1, 1,185 trades) for falls on ordinary volume and -0.22% on heavy volume.

- **Data:** my Alpaca SIP daily panel, 2020-06 to 2026-12-18, split-adjusted, dividends not added
  (Mandel's panel is dividend-adjusted). Funds excluded. Delisted names are included only where
  Alpaca serves them; how many is counted and printed.
- **Eligible on day i:** raw close at least $5, median daily dollar volume of the 60 sessions
  before at least $5M, not an S&P 500 member that day, a price today, yesterday and at the next open.
- **Event:** close-to-close return at least 8 points below the equal-weight mean of eligible
  stocks that day; "quiet" if share volume is under 2 times the median of the 60 sessions before.
- **Trade:** buy the next open, sell the close five sessions after the fall (last price carried if
  trading stops). Minus the mean of all eligible stocks over the same span, minus 0.4%. After any
  fall, quiet or heavy, that stock is not traded again until the five sessions are over, as in
  Mandel's code.
- **Pass (all):** mean at least +0.5%, t at least 2.5 clustered by day, both halves of the events
  positive, positive without 2020, at least 1,000 events. If only survivors are in the panel a pass
  counts as inconclusive. Heavy-volume falls are printed beside it and are not a claim.
- **Deviation:** index membership comes from Mandel's archived Wikipedia list (members on
  2026-10-14, dated changes undone backwards), not the GitHub file Mandel named, which is outside
  this session's access. Changes after 2026-10-14 are missed.

Trial count rises by 1 to 1,350.
