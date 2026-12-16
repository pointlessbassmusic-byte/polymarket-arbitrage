# Entertainment and culture contracts with measurable leading data: where a published number already holds the answer (web sweep 2, culture lane)

- **Authors / kind:** survey of venue contract terms, a Kalshi API read, two peer-reviewed forecasting papers (Goel et al. PNAS 2010; Pathak, Rothschild, Dudik 2015), one working paper on Kalshi pricing (Burgi, Deng, Whelan 2026), an HSX efficiency abstract (McKenzie 2013), and trade-press cases.
- **Links:** https://kalshi-public-docs.s3.amazonaws.com/contract_terms/RT.pdf · https://kalshi-public-docs.s3.amazonaws.com/contract_terms/TOPSONG.pdf · https://www2.gwu.edu/~forcpgm/2026-001.pdf · https://researchdmr.com/files/ForecastingOscar.pdf · https://pmc.ncbi.nlm.nih.gov/articles/PMC2955127
- **Coverage confidence:** 0.69 (22 of 32 cited sources opened in full; 2 at abstract level; 5 from search snippets; 3 not opened: Kalshi's fee schedule PDF and its Rotten Tomatoes page returned 429, the UCD copy of Burgi et al. returned 403).
- **Date researched:** 2026-12-15. **How much was read:** full text of the four Kalshi contract-term files, the CFTC SLATECOUNT filing, Pathak et al. (prediction-market section in detail), Burgi et al. (data, categories, maker-taker), Goel et al. PNAS and "Prediction Without Markets" (movie section). A read-only pass over Kalshi's public API listed 2,674 entertainment series and checked settled counts. No paper on Thursday previews, Sunday estimates or Tomatometer drift was found.
- **Selected because:** the lane asked which public data lead culture contracts. The one property that made the Fed edge real is a deep source pricing the identical event against a thin crowd. Several culture contracts close after the measured week ends, while the settlement source's own partial data is public.

## What it says

- **Venue map (Kalshi API, 2026-12-15).** 2,674 entertainment series: 179 Rotten Tomatoes, 97 Spotify, 84 Billboard, 75 Oscar, 61 Grammy, 28 Emmy, 20 Netflix. 2,667 use the quadratic fee with multiplier 1 and no maker fee; 7 have maker fees. No series in any category settles on opening-weekend gross. The only box-office-sourced Kalshi contract found counts wide releases (SLATECOUNT).
- **Fees.** Kalshi taker fee is 0.07 x C x p(1-p), rounded up (Burgi et al.; about 1.77% of a 50c contract on a 100-lot). Kalshi says award ceremonies sometimes carry different fees. Polymarket's international book charges Culture takers 0.01 x p(1-p) and makers nothing; it is a read-only reference here. Polymarket US charges takers 0.0695 x p(1-p) in the repo's notes; whether it lists culture markets was not confirmed.
- **Publication lag.** The measured week ends before the book closes:
  - Netflix #1 show: the week runs Monday to Sunday, and the Kalshi market closes Monday 23:59 ET. The chart is published Tuesday.
  - Billboard 200 #1: the tracking week runs Friday to Thursday, and the market closes Sunday 23:59 ET. Hot 100 #1 follows the same calendar (last trade Sunday, chart Tuesday).
  - Verifier check (2026-12-16): the lag is already priced. On the Nov 30 Netflix show event the eventual winner's Kalshi bid was 0.98 by Friday Nov 27 17:00Z, three days before the close, and the runner-up was at 0.01. On the 8 KXTOPALBUM settled events inspected, the winner's last price was 0.98-0.99. Billboard posts its Billboard 200 #1 story on Sunday afternoon (a republished Billboard story stamped Sunday 19:31 UTC), before the 23:59 ET close, so a Sunday 18:00 ET entry would trade after the answer is public.
- **Settlement snapshot.** Under the snapshot rule, Rotten Tomatoes contracts settle on the All Critics Tomatometer at 10:00 AM ET on the Monday after wide release. Strikes are integers, "above" is strict, and later revisions do not count. In one documented case, Above 84/85/86 traded at 91c/42c/3c the Saturday before. The score settled at 86.
- **Awards.** Pathak et al. (2013 Oscars, 24 categories) find other awards shows (guild awards, BAFTA, Globes, Critics Choice) carry most of a fundamental model's power and box office does not. They also find Betfair prices too moderate. Their best transform raised prices to the power 1.51 + 0.019t (t from -40 to 0 days), and PredictWise used 1.32 ex ante. This is one season, fitted in sample. In 2026 the market favourite won 19 of 24 Oscar categories. Numlock finds all but two precursors predict worse than ten years earlier. FutureSearch puts the DGA at 85% for Best Director (2000-2025).
- **Kalshi pricing.** Burgi et al. (46,282 contracts, 2021 to April 2025): makers lose 9.64% and takers 31.46%. Contracts under 10c lose over 60%. In entertainment (n = 25,541) the longshot slope is 0.020 (se 0.012, not significant), but the intercept is -2.809 and the F-test still rejects unbiased prices (p 0.000): pre-fee profit is negative across the price range, not flat. The paper also reports that makers buying contracts above 50c earn small, statistically significant positive returns (pooled, not by category). The bias weakened in 2025. Median contract volume is $8,982.
- **Box office.** HSX beat a screens-plus-search model by only 6% in log RMSE (0.65 vs 0.69, 97 films). Search adds nothing over budget, screens and HSX (0.85 vs 0.94 correlation). HSX over-predicts small films and under-predicts large ones (McKenzie, 141 films). International Polymarket bracket markets settle on The Numbers final actuals, including Thursday previews. Studio Sunday estimates are public before that.
- **Music.** Consumption charts (Billboard, Spotify and the other streaming charts) publish their components daily. For Billboard rank, an autoregressive model scores 0.70 correlation and adding search lifts it to 0.87, mostly by catching fast drop-off (Goel et al.). Billboard weighted on-demand streams more from the chart dated 2026-01-17, and YouTube stopped supplying data.
- **Source manipulation.** On 2026-06-29 a song reached #1 on Spotify's US daily chart after a 70% one-day jump. Spotify later removed more than 500,000 streams. Kalshi's ~$3M June market had already settled on the inflated chart.

## Evidence quality

**Rating: mixed.** The forecasting papers are peer-reviewed but old (2008-2013 data) and small. The Oscar extremizing result is one season, in sample. The Kalshi pricing paper is a working paper with a pooled maker-taker split. Everything specific to the lag mechanism comes from contract terms and one API read, not from a measured edge. No systematic study exists of Thursday previews, Sunday estimates or Tomatometer drift. Treat every claim here as a hypothesis.

## What Mandel adopts

- `netflix-daily-top10-vs-kalshi-weekly-rank`: Netflix's own daily Top 10 during the measured week vs the Kalshi #1 price at Monday evening. Forward recorder needed for daily lists.
- `billboard200-no1-vs-hits-projection`: HITS building-chart #1 vs Kalshi KXTOPALBUM at Sunday 18:00 ET (107 settled events).
- `spotify-daily-sum-vs-kalshi-hot100-no1`: summed Spotify US streams over the tracking week vs the Hot 100 #1 price.
- `spotify-daily-vs-kalshi-weekly-chart`: summed daily streams vs Kalshi's weekly Spotify chart (72 settled events).
- `tomatometer-snapshot-binomial-vs-kalshi`: beta-binomial path model of the Monday snapshot from the current count, with integer and strict-above rules.
- `awards-favourite-extremizing-kalshi`: buy favourites in [0.60, 0.92] after the last precursor, hold to the ceremony. Testable now on Kalshi history.
- `kalshi-culture-maker-touch`: strict-fill maker replay on culture markets. Testable now, upper bound only.
- `precursor-model-vs-kalshi-awards`: low prior; models lose to prices elsewhere.
- `box-office-sunday-estimate-vs-brackets` and `thursday-previews-multiplier-vs-brackets`: read-only measurement on the international book. No US-legal venue lists the product, so no trade.
- `attention-decay-vs-kalshi-hot100-position`: Wikipedia pageviews vs chart-position drop-off. Low prior.

## What Mandel holds loosely or rejects

- The Google "94% accuracy" box office claim: whitepaper not opened, and the metric is variance explained, not trading accuracy.
- Search or pageviews as a box office signal: they add nothing once screens and a market price exist (Goel et al.).
- Any edge on Spotify-settled contracts without a manipulation control: the settlement source has been moved, and settled, once already.
- Pathak et al.'s extremizing coefficient as a sizing input: one season, in sample, on Betfair, not Kalshi.
- Trading the international Polymarket book: barred; reference only.

## Design implications

- Build recorders before tests: Netflix daily Top 10, Spotify daily streams, Tomatometer hourly counts, HITS posts and studio estimates, each stamped by fetch time. The Kalshi side is already archived in its public API.
- Score each lag candidate only on information stamped before the price time. A good result against these books is a leak until the timestamps are checked.
- Report every chart contract with and without weeks later flagged for stream removal or chart revision.
- Read each event's close time from the API rather than the template; templates and series differ.
- Thin books: require a fresh trade or two-sided quote within two hours, and size so one manipulated settlement changes nothing.

## Verifier notes (2026-12-16)

- Kalshi's live series map changes: the API listed 2,684 entertainment series on 2026-12-16 (2,674 a day earlier). KXSPOTIFYW's last settled event is dated 2026-07-02 and it had no open events on 2026-12-16, so it is dormant. KXHOT100 holds only 18 settled events from 2022. The weekly Hot 100 #1 series now trading was not located. KXNETFLIXSHOWRANKD, a daily Netflix #1 series settled on FlixPatrol at 11:50 PM ET, has one settled event (May 2025), so it is not an archive of daily lists.
- The Spotify manipulation case settled a monthly market (most-streamed US song of June), not a weekly one.
- Dropped by the verifier: the culture maker replay (a subset of T-411, already not_supported on Kalshi), both box-office candidates (no US-legal venue), the weekly Spotify chart (dormant series), the pageview position test (no settled series; attention class blocked), and the precursor model (about two ceremonies of Kalshi data).

## Sources used

- Kalshi RT contract terms (full). https://kalshi-public-docs.s3.amazonaws.com/contract_terms/RT.pdf
- Kalshi TOPSONG contract terms (full). https://kalshi-public-docs.s3.amazonaws.com/contract_terms/TOPSONG.pdf
- Kalshi STREAMRANK contract terms (full). https://kalshi-public-docs.s3.amazonaws.com/contract_terms/STREAMRANK.pdf
- Kalshi public API, entertainment series and settled events (full). https://api.elections.kalshi.com/trade-api/v2/series?category=Entertainment
- Kalshi API, Netflix #1 event Nov 30 2026 (full). https://api.elections.kalshi.com/trade-api/v2/events/KXNETFLIXRANKSHOW-26NOV30?with_nested_markets=true
- Kalshi API, Billboard 200 #1 settled events (full). https://api.elections.kalshi.com/trade-api/v2/events?series_ticker=KXTOPALBUM&status=settled
- CFTC, Kalshi SLATECOUNT self-certification (full). https://www.cftc.gov/filings/ptc/ptc08172617889.pdf
- Kalshi help, fees (full). https://help.kalshi.com/en/articles/13823805-fees.md
- Kalshi fee schedule PDF (not opened, 429). https://kalshi.com/docs/kalshi-fee-schedule.pdf
- Kalshi Rotten Tomatoes settled-score page (not opened, 429). https://kalshi.com/culture/rotten-tomatoes-scores
- Burgi, Deng, Whelan, "Makers and Takers" (full, GWU copy). https://www2.gwu.edu/~forcpgm/2026-001.pdf
- Same paper, UCD copy (not opened, 403). https://www.ucd.ie/economics/t4media/WP2025_19.pdf
- Pathak, Rothschild, Dudik, Oscar forecasting comparison (full). https://researchdmr.com/files/ForecastingOscar.pdf
- Goel et al., "Predicting consumer behavior with Web search", PNAS (full). https://pmc.ncbi.nlm.nih.gov/articles/PMC2955127
- Goel et al., "Prediction Without Markets" (full). https://5harad.com/papers/pred-wo-markets.pdf
- McKenzie 2013, HSX vs prediction game (abstract). https://ideas.repec.org/a/eee/iepoli/v25y2013i2p70-80.html
- Mestyan, Yasseri, Kertesz, Wikipedia and box office (abstract). https://arxiv.org/abs/1211.0970v3
- Google, "Quantifying Movie Magic" (snippet). https://adwords.googleblog.com/2013/06/quantifying-movie-magic-with-google.html
- Polymarket fee docs (full). https://docs.polymarket.com/trading/fees.md
- International Polymarket opening-weekend rules via Coinstats (full). https://coinstats.app/prediction-markets/odds/culture/i-play-rocky-opening-weekend-box-office-20261116/
- OddsShopper, Kalshi Rotten Tomatoes settlement (full). https://www.oddsshopper.com/articles/prediction-markets/kalshi-rotten-tomatoes-markets
- Music Business Worldwide, Spotify stream removal after Kalshi settlement (full). https://musicbusinessworldwide.com/spotify-slashes-streams-hit-song-after-suspicious-activity-on-prediction-market-kalshi
- CasinoBeats, 2026 Oscars market volume and upsets (full). https://casinobeats.com/2026/03/16/oscars-prediction-markets-over-200m-trading-volume/
- Numlock Awards, precursor accuracy trend (full; rates in unreadable charts). https://awards.substack.com/p/what-awards-are-getting-better-at
- FutureSearch, precursor awards 2000-2025 (full). https://futuresearch.ai/oscars/
- Netflix Tudum Top 10 (full). https://www.netflix.com/tudum/top10
- kworb Spotify US daily (full). https://kworb.net/spotify/country/us_daily.html
- HITS Daily Double midweek projections (snippet). https://hitsdailydouble.com/news/charts/midweek-projections-carti-2025-03-18
- Luminate equivalent weighting (snippet). https://support.luminatedata.com/portal/en/kb/articles/equivalent-weighting
- MBW on Billboard 2026 streaming weights (snippet). https://www.musicbusinessworldwide.com/on-demand-streams-to-count-more-under-billboards-new-method-for-measuring-chart-hits
- FlixPatrol title rankings (snippet). https://flixpatrol.com/title/day-shift/rankings/
- Repo: Polymarket US fee notes (full). /home/user/pointless-repo/sportsbot/exchanges/polymarket_us.py
