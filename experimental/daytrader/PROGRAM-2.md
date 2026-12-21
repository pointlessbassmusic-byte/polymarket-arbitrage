# daytrader program 2: where the IBS reversal's money sits, at measured costs

Pre-registered 2026-12-21, before any quote row was read. Data: the derived bp rows that Mandel's
existing quote job (`deploy/quotes`, `mandel/data/alpaca_quotes.py`) pushes to branch
`capture/quotes` once the user runs it on the paper box. This program fetches nothing itself and
never handles keys. Registry rows: DT-4a, DT-4b, DT-4c. Harness: `program2.py`, committed before the
rows exist.

## Question

T-332 says SPY closes with IBS < 0.2 are followed by a higher close-to-close return. DT-1a found the
next-day daytime part of that small and fading (+1.7 bp net in its second half). T-549 says the
overnight leg is the strong side. With real quotes, which leg pays: close-to-09:31 (overnight),
09:31-to-close (the day trade), or close-to-close? And does picking IBS nights add to the
every-night overnight hold that Mandel's sleeve already runs?

## Data and legs (per ETF, SPY/QQQ/IWM, sessions 2018-01-02 to the last captured session)

Signal: IBS of the ETF on session d-1 < 0.2, from Yahoo's daily bars (`daily-history-*`, refreshed
to cover the captured window). Let o_d, c_d be Yahoo's official open and close, div_d the dividend
going ex on d in bp (from the adjclose factor), and m_d = open_mid_bp, s_d = open_spread_bp from the
capture row (the 09:31:00 ET NBBO).

- Leg A (overnight, buy MOC, sell at the 09:31 bid): A = ln(o_d / c_{d-1}) + m_d + div_d - s_d/2 - k
- Leg C (day trade, buy at the 09:31 ask, sell MOC): C = ln(c_d / o_d) - m_d - s_d/2 - k
- Leg B (close to close, both MOC, as T-332): B = ln(c_d / c_{d-1}) + div_d - 2k

k is the market-on-close cost per side: **1 bp** primary (about T-744's 1.5 bp bar), 2 bp sensitivity.
A session without a valid 09:31 quote or with a dropped mid field is excluded from A and C and
counted. Basket per date = the mean over the ETFs signalled that day (as in DT-1).

## Claims (family of 3, Holm one-sided alpha 0.05)

- **DT-4a**: the mean Leg A on IBS dates is > 0.
- **DT-4b**: the mean Leg A on IBS dates exceeds the mean Leg A on non-IBS dates of the same basket
  (Welch t). This asks whether IBS selection adds to an every-night overnight hold.
- **DT-4c**: the mean Leg C on IBS dates is > 0 (the same-day trade the user asked about).

Statistic: NW t (5 lags) on the per-date basket series (Welch t for DT-4b).
Pass bar, each: Holm-significant; same sign and > 0 in both halves (split at the median date);
> 0 on at least 2 of 3 ETFs; at least 300 signal dates with quotes. **Supported** if all hold;
**not supported** if the mean <= 0 or t < 1; otherwise **inconclusive**.

Reported, not trials: Leg B; k = 2 bp; the 09:30:30 variant; spread and mid-gap distributions on
signal versus other days; the DT-2 subset (all three weak); DSR at the cumulative daytrader N = 13.

Disclosed contamination: the 2018-2026 daily returns were already seen by T-332, T-570 and DT-1a.
What is new here is the measured 09:31 cost and the split of each day into its legs.

## DT-2 forward shadow (Mandel's call, 2026-12-21)

DT-2 is kept as a **forward paper shadow, tracked for decay and not funded**. Counted forward
signal days are those after 2026-12-21 only (no backfill). The record is computed from public
daily bars by `dt2.py`'s rule. Read at 100 forward signal days (about 3.5 years at ~28 a year), or
earlier only to kill it: if the forward mean net of 4 bp is <= 0 at 50 days, it is retired.

## Addendum 2026-12-21 (before any quote row was scored)

Mandel will not push a `capture/quotes` branch: the rows are licensed SIP data and the repository is
public. The rows are instead fetched in this session with Mandel's same `alpaca_quotes.session_rows`
for SPY, QQQ and IWM, kept in `data/p2/` (git-ignored). Daily opens and closes come from the archive's
`daily-history-*` (to 2026-12-14), so the window ends there. Claims, statistics and pass bars are
unchanged; only the place the rows are read from changed.
