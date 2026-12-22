# Forward read: gold overnight into long-bond auction days (registered 2026-12-22, before any forward row is read)

Origin: program 5 batch 10 (event scan), test 10.10. GLD's night (prior 16:00 to the 09:30 open) into 10/20/30-year
auction sessions was +16.9 bp against +3.9 bp on other nights over 338 auction days (2016-2020 t 2.65; 2021-2026 t 1.79,
short of the bar of 2; SLV t 3.44). A near miss from a scan of 108 cells, so it is treated as a candidate only.
No new data or trade: this reads the gold nights already logged by the metals_overnight forward record
(P2_forward.jsonl, field gld_bp, sessions after 2026-12-21) and the auction calendar used by AUCTION.md.
Rule: split the logged nights by whether the session is a 10/20/30-year auction day closing at 13:00. Read ONCE, when
68 auction-day nights are logged: pass if mean(auction nights) - mean(other nights) > 0 with Welch t >= 2.
If it passes, the overnight metals rule gains an auction-day tilt for Mandel to consider; if not, the cell is closed.
Reader: experimental/forward/auction_gold_read.py (also printed by `auction_forward.py read`).
