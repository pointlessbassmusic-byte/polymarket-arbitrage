"""Store batch 27's bundles from files pulled on 2026-12-23. BATCH27_DIR holds SPY-10m.json.gz, QQQ-10m.json.gz, IWM-10m.json.gz and
SPY-1m.json.gz (Alpaca SIP bars, raw, rows [t, o, h, l, c, v]), the two Ken French daily csv files, and fomc8093.json (last day of each
heading on federalreserve.gov/monetarypolicy/fomchistorical<year>.htm that reads "Meeting", conference calls left out)."""

import datetime as dt
import gzip
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

from mandel.archive import Archive

NY = ZoneInfo("America/New_York")
NOTE = "bars stamped by open; full regular sessions only; local only (market data licence)"


def sessions(path: Path, minutes: int, keep) -> dict:
    out = defaultdict(dict)
    for t, o, h, lo, c, v in json.load(gzip.open(path, "rt")):
        x = dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(NY)
        k = (x.hour * 60 + x.minute - 570) / minutes
        if 0 <= k < 390 / minutes:
            out[str(x.date())][int(k)] = keep(o, h, lo, c, v)
    n = 390 // minutes
    return {d: [b[i] for i in range(n)] for d, b in sorted(out.items()) if len(b) == n}


def french(path: Path) -> dict:
    out, head = {}, None
    for line in path.read_text().splitlines():
        p = [x.strip() for x in line.split(",")]
        if p[0] == "" and len(p) > 5:
            if head:
                break                                   # the second table is equal weighted
            head = p
        elif head and len(p) == len(head) and p[0].isdigit():
            out[f"{p[0][:4]}-{p[0][4:6]}-{p[0][6:]}"] = dict(zip(head[1:], map(float, p[1:])))
    return out


def row(day: str, value: dict) -> dict:
    return {"observed_at": day + "T21:00:00+00:00", "available_at": day + "T21:00:00+00:00", "value": value}


def main(src: Path) -> None:
    a = Archive()
    ten = [row(d, {"sym": s, "day": d, "bars": b}) for s in ("SPY", "QQQ", "IWM") for d, b in sessions(src / f"{s}-10m.json.gz", 10, lambda *x: list(x)).items()]
    one = [row(d, {"day": d, "bars": b}) for d, b in sessions(src / "SPY-1m.json.gz", 1, lambda o, h, lo, c, v: [o, c, v]).items()]
    f12, f10 = french(src / "12_Industry_Portfolios_Daily.csv"), french(src / "10_Industry_Portfolios_Daily.csv")
    fr = [row(d, {"day": d, "BusEq": f12[d]["BusEq"], "Utils12": f12[d]["Utils"], "HiTec": f10[d]["HiTec"], "Utils10": f10[d]["Utils"]}) for d in sorted(f12) if "1979" <= d < "1995" and d in f10]
    fed = [row(d, {"day": d}) for d in json.loads((src / "fomc8093.json").read_text())]
    for name, rows, recipe, tags in (
            ("alpaca-10m-sessions-spy-qqq-iwm-2026-12-22", ten, "data.alpaca.markets v2 bars, 10Min, sip, raw, 2016-01-04 to 2026-12-22; " + NOTE, ["alpaca", "intraday"]),
            ("alpaca-1m-sessions-spy-2026-12-22", one, "data.alpaca.markets v2 bars, 1Min, sip, raw, SPY, [open, close, volume]; " + NOTE, ["alpaca", "intraday"]),
            ("french-tech-utilities-daily-1979-1994", fr, "Ken French data library, 12 and 10 industry daily files, value weighted, percent", ["french"]),
            ("fomc-scheduled-meetings-1980-1993", fed, "federalreserve.gov fomchistorical<year>.htm headings that read Meeting; the last day of each; conference calls left out", ["fomc"])):
        a.store(name, "data", rows, recipe=recipe, tags=tags, schema={"value": "see mandel/data/batch27_store.py"}, in_git=False)
        print(name, len(rows), rows[0]["value"].get("day"), rows[-1]["value"].get("day"))


if __name__ == "__main__":
    main(Path(os.environ.get("BATCH27_DIR") or sys.exit("set BATCH27_DIR")))
