"""Archive bundles for the observed-value tests T-906 (KXHIGH post-peak) and T-925 (monthly rain after the CLI).

The keyless fetch scripts live in mandel/data/observed_fetch/ (see its README); this module turns their output into
two out-of-git archive bundles the batch16 harnesses read.
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import sys

WX_DIR = os.environ.get("MANDEL_WX_DIR", "mandel/ml_data/wx/")


def high_rows(wx_dir: str = WX_DIR) -> list[dict]:
    seen, out = set(), []
    for fn in sorted(glob.glob(os.path.join(wx_dir, "high_rows*.jsonl"))):
        with open(fn) as fh:
            lines = fh.readlines()
        for line in lines:
            try:
                v = json.loads(line)
            except ValueError:
                continue
            if v["event"] in seen:
                continue
            seen.add(v["event"])
            out.append(v)
    return out


def rain_episodes(wx_dir: str = WX_DIR) -> list[dict]:
    out = []
    with open(os.path.join(wx_dir, "rain_episodes.jsonl")) as fh:
        lines = fh.readlines()
    for line in lines:
        d = json.loads(line)
        for e in d["episodes"]:
            out.append({**e, "event": d["event"], "station": d["station"], "n_cli": d["n_cli"]})
    return out


def store(wx_dir: str = WX_DIR, archive=None) -> dict:
    from mandel.archive import Archive
    archive = archive or Archive()
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    hr = [{"source": "kalshi+iem", "kind": "high-observed-1900", "key": v["event"], "observed_at": now, "available_at": now,
           "value": v} for v in high_rows(wx_dir)]
    archive.store("kalshi-high-observed-1900", "data", hr,
                  recipe=("mandel/data/observed_fetch/{wx_events,hist_markets,high_fetch}.py: Kalshi KXHIGH* settled events "
                          "and markets, IEM ASOS routine hourly METAR (report_type=3) running max to 18:40 LST, hourly candle "
                          "ending 19:00 LST on the bucket holding it (keyless)"),
                  tags=["kalshi", "weather", "temperature", "T-906"], in_git=False,
                  schema="value = {event, series, cli, day, n_obs, rmax, ticker, result, lo, hi, margin, settled_bucket, quote{ts,ask,bid}, skip}")
    ep = rain_episodes(wx_dir)
    rr = [{"source": "kalshi+iem", "kind": "rainm-cli-episode", "key": e["ticker"], "observed_at": now, "available_at": now,
           "value": e} for e in ep]
    archive.store("kalshi-rainm-cli-episodes", "data", rr,
                  recipe=("mandel/data/observed_fetch/{wx_events,rain_fetch}.py: Kalshi monthly rain settled events, IEM AFOS "
                          "CLI issuances (month-to-date precipitation, WMO header time), first issuance passing each above-strike, "
                          "Kalshi public trades on that strike from issuance - 24 h to close (keyless)"),
                  tags=["kalshi", "weather", "rain", "T-925"], in_git=False,
                  schema="value = {event, station, ticker, strike, type, result, issued, mtd, close, trades[{t,side,p,n,id}]}")
    return {"high_rows": len(hr), "rain_episodes": len(rr)}


if __name__ == "__main__":
    print(store(sys.argv[1] if len(sys.argv) > 1 else WX_DIR))
