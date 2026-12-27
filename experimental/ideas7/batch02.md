# Batch 2: the same data with less noise, and its unused parts (registered 2026-12-27, before any of these is computed)

What was seen first: batch 1's results, above. So 2.1 is a second look at 1.2 and is labelled a variation; 2.2 to 2.5 use columns not touched yet (sales forecasts, the
spread between the highest and lowest forecast, the most recent forecast).
Method. Each month, a cross-section regression of the month's return on the signal and controls, all as percentile ranks from 0 to 1. Controls, fixed now: return from
month -12 to -1, last month's return, 60-session volatility, dollar volume. The slope is the return difference between the best and worst name on the signal, at equal
controls (Fama and MacBeth 1973). It removes most of the junk-rally noise. Universe, clock, entry and costs as in batch 1; a name also needs 252 prior sessions
(at least 230 with prices) for the momentum control.
Parts for all: A 2022-2026 slope, t >= 2. B 2018-2021 slope, t >= 1. C the top tenth on the signal minus the universe average, all years, net of 20 bp a round trip, t >= 1.
Newey-West, 3 lags.

2.1 Three-month revision of this year's earnings forecast (variation of 1.2).
2.2 Three-month revision of this year's sales forecast (table sales_estimate, same rule: same fiscal year end, over the old consensus).
2.3 Agreement: minus (highest - lowest forecast) / max(|consensus|, $0.10), this fiscal year. (Diether, Malloy and Scherbina 2002: disagreement precedes low returns.)
2.4 Newest forecast ahead of the average: (recent - consensus) / max(|consensus|, $0.10), current quarter if present, else this fiscal year.
2.5 All together: the average of the percentile ranks of 2.1, 2.2, 2.3 and 2.4 (at least three present).
If 2.5 or any single one passes, the next step is a fresh check on the names left out here (one or two analysts, or $0.5 to 2 million a day), then a forward record.
If none passes, the analyst data is closed for monthly trading.
