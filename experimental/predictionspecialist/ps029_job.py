"""PS-029 job for the box's signed read-only Kalshi reader (contract: mandel/live/kalshi_read.py).

    job(reader, out_dir)      reader.get only (GET under /trade-api/v2); stops on Refused.

PS-027's three reads (liveness; streak reversal at the minute-1 ask; favourite at 0.95-0.99 late in the window), code
unchanged, on eight more Kalshi 15-minute series never tested here: silver, WTI, Brent, natural gas (Pyth price at the
close) and HYPE, BNB, ZEC, ADA (CF Benchmarks). Needs ps027_job.py and ps023_job.py beside it.
Research only: public market data in, files out. No order, no account endpoint, no key handling.

Call bound: at most MAX_CALLS = 2,500 reader.get calls. Expected about 1,500 (8 series, about 50 listing pages, three
candle calls per 11 consecutive close times). Resumable: cached under out_dir/raw/ps029 (stays on the box).
Summary: out_dir/summary/ps029.json (a few kB, no account data).
"""
import json
from pathlib import Path

import ps023_job as base
import ps027_job as p27

SER = {"silver": "KXSILVER15M", "wti": "KXWTI15M", "brent": "KXBRENT15M", "natgas": "KXNATGAS15M",
       "hype": "KXHYPE15M", "bnb": "KXBNB15M", "zec": "KXZEC15M", "ada": "KXADA15M"}
MAX_CALLS = 2500


def job(reader, out_dir):
    out_dir = Path(out_dir)
    old = base.SER, p27.SER, p27.MAX_CALLS
    base.SER = p27.SER = SER                              # the reused functions report per series from this mapping
    p27.MAX_CALLS = MAX_CALLS
    c = p27.Cache(reader, out_dir / "raw" / "ps029")
    status, res = "complete", {}
    try:
        M, fees = p27.fetch(c)
        res = dict(fees=fees, liveness=p27.liveness(M), streak_reversal=base.score(M), late_favourite=p27.favourite(M))
    except Exception as e:
        if type(e).__name__ not in ("Refused", "Budget"):
            raise
        status = "stopped: " + str(e)[:120]
    finally:
        base.SER, p27.SER, p27.MAX_CALLS = old
    s = dict(test="PS-029", status=status, calls_this_run=c.calls, rows=res,
             note="returns in cents per contract held to settlement, taker net of ceil(7 x 100 x p x (1-p))/100 cents; clusters = close times")
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "ps029.json").write_text(json.dumps(s, indent=1))
    return s
