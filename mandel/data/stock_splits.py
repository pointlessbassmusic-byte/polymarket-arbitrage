"""Split dates of every archived S&P 500 member from Yahoo's chart feed: python3 -m mandel.data.stock_splits <work file>

One call a symbol, two seconds apart, no retry; a 401, 403 or 429 ends the run and the work file keeps what was read, so a later run goes on from there."""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from mandel.archive import Archive

NAME, URL = "yahoo-splits-sp500-members", "https://query1.finance.yahoo.com/v8/finance/chart/{}"


def splits(body: dict) -> list:
    """[(ex day, shares after per share before)] of one chart answer."""
    r = ((body.get("chart") or {}).get("result") or [{}])[0]
    ev = ((r.get("events") or {}).get("splits") or {}).values()
    return sorted((datetime.fromtimestamp(e["date"], timezone.utc).date().isoformat(), e["numerator"] / e["denominator"]) for e in ev if e.get("denominator"))


def main(work: str) -> None:
    from mandel.experiments.batch40_own_ideas import stock_panel
    f = Path(work)
    seen = {json.loads(x)["symbol"] for x in f.read_text().splitlines()} if f.exists() else set()
    P = stock_panel(Archive())
    want = [s for j, s in enumerate(P["sym"]) if P["M"][:, j].any()]
    with httpx.Client(timeout=30) as c, f.open("a") as out:
        for s in want:
            if s in seen:
                continue
            r = c.get(URL.format(s), params={"period1": 0, "period2": int(time.time()), "interval": "3mo", "events": "split"})
            if r.status_code in (401, 403, 429):
                raise SystemExit(f"refused: {r.status_code} at {s}")
            out.write(json.dumps({"symbol": s, "status": r.status_code, "splits": splits(r.json()) if r.status_code == 200 else []}) + "\n")
            out.flush()
            time.sleep(2)
    R = [json.loads(x) for x in f.read_text().splitlines()]
    now = datetime.now(timezone.utc).isoformat()
    rows = [{"source": "yahoo", "kind": "split", "key": r["symbol"], "observed_at": f"{d}T13:30:00+00:00", "available_at": now, "value": {"symbol": r["symbol"], "ex_date": d, "ratio": q}} for r in R for d, q in r["splits"]]
    bad = [r["symbol"] for r in R if r["status"] != 200]
    Archive().store(NAME, kind="data", rows=rows, recipe=f"python3 -m mandel.data.stock_splits <work file>; {len(R)} symbols asked, {len(bad)} without an answer. Yahoo data: local disk only", tags=["splits", "sp500"], schema={"value": "symbol, ex_date, ratio (shares after per share before)"}, in_git=False)
    print(len(R), "symbols", len(rows), "splits", len(bad), "without an answer")


if __name__ == "__main__":
    main(sys.argv[1])
