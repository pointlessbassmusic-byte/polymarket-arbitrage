# Observed-value fetch scripts (T-906, T-925)

Keyless scripts, run from this folder in order. Output goes to `$MANDEL_WX_DIR`
(default `mandel/ml_data/wx/`, gitignored).

1. `wx_events.py rain` and `wx_events.py high`: settled Kalshi events per series (`/events`, `/historical/events`).
   Needs `kalshi_series.json` (the `/series` listing) in the output folder.
2. `hist_markets.py`: KXHIGH markets settled before the historical cutoff (`/historical/markets?series_ticker=`).
3. `rain_fetch.py`: for each monthly rain event, every CLI issuance from the IEM AFOS archive
   (`cgi-bin/afos/retrieve.py`, WMO header time = AFOS entered time), the first issuance whose month-to-date
   passes each above-strike, and the Kalshi public trades on that strike from issuance - 24 h to close.
4. `high_fetch.py K N` (shards): IEM routine hourly METAR (`report_type=3`) per CLI station, the running max of
   readings valid from local standard midnight to 18:40 LST, the bucket holding it, and Kalshi's hourly candle
   ending 19:00 LST for that bucket (`/series/.../candlesticks`, `/historical/markets/.../candlesticks`).

`python3 -m mandel.data.kalshi_observed` stores the two archive bundles from that output.
