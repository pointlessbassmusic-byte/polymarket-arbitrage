"""R1 (experimental/web2/PREREGISTRATION.md @ 2dcc4e4): recency of the current ETF links.
Writes experimental/web2/results/R1.json. Never overwrites."""
import datetime as dt, gzip, json, os
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "experimental", "web2", "results", "R1.json")
END = dt.date(2026, 9, 30); RECENT = dt.date(2016, 10, 1)


def load(sym):
    rows = {}
    with gzip.open(os.path.join(ROOT, f"mandel/archive/data/daily-history-{sym}.jsonl.gz"), "rt") as f:
        for l in f:
            v = json.loads(l)["value"]
            if None in (v.get("open"), v.get("close"), v.get("adjclose")) or v["close"] <= 0:
                continue
            rows[dt.datetime.fromtimestamp(v["t"], dt.timezone.utc).date()] = (v["open"], v["close"], v["adjclose"])
    return sorted((d,) + rows[d] for d in rows if d <= END)


def stats(pairs):
    full = np.array([x for _, x in pairs]); rec = np.array([x for d, x in pairs if d >= RECENT])
    dfull = full.mean() / full.std(ddof=1); drec = rec.mean() / rec.std(ddof=1)
    return {"n_full": len(full), "mean_full_bp": float(full.mean()), "d_full": float(dfull),
            "n_recent": len(rec), "mean_recent_bp": float(rec.mean()), "d_recent": float(drec),
            "f_rec": float(min(1.0, max(0.0, drec / dfull))) if dfull > 0 else 0.0, "first": str(pairs[0][0])}


def overnight(sym):
    r = load(sym); out = []
    for i in range(1, len(r)):
        d, o, c, a = r[i]; _, o0, c0, a0 = r[i - 1]
        f = (a / c) / (a0 / c0)
        out.append((d, (o / c0 * f - 1) * 1e4 - 2.0))
    return out


def cc(r, i):
    return (r[i][3] / r[i - 1][3] - 1) * 1e4


def preholiday(sym):
    r = load(sym); out = []
    for i in range(1, len(r) - 1):
        d, nd = r[i][0], r[i + 1][0]
        gap = [d + dt.timedelta(k) for k in range(1, (nd - d).days)]
        if any(x.weekday() < 5 for x in gap):
            out.append((d, cc(r, i)))
    return out


def month_end(sym):
    r = load(sym); out = []
    by = defaultdict(list)
    for i, x in enumerate(r):
        by[(x[0].year, x[0].month)].append(i)
    for idx in by.values():
        if len(idx) >= 3:
            i = idx[-1]
            out.append((r[i][0], cc(r, i)))
    return out[:-1] if out and out[-1][0].month == END.month and out[-1][0] != END else out


def tom(sym):
    r = load(sym); by = defaultdict(list); keep = set()
    for i, x in enumerate(r):
        by[(x[0].year, x[0].month)].append(i)
    for idx in by.values():
        keep.update(idx[:3]); keep.update(idx[-4:])
    return [(r[i][0], cc(r, i)) for i in sorted(keep) if i > 0]


if __name__ == "__main__":
    res = {"T-549 overnight QQQ": stats(overnight("QQQ")), "T-549 overnight IWM": stats(overnight("IWM")),
           "T-349 pre-holiday IWM": stats(preholiday("IWM")), "T-574 IEF month end": stats(month_end("IEF")),
           "T-559 turn of month SPY": stats(tom("SPY")),
           "preregistration": "experimental/web2/PREREGISTRATION.md @ 2dcc4e4",
           "scored_at": dt.datetime.now(dt.timezone.utc).isoformat()}
    if os.path.exists(OUT):
        print("exists"); raise SystemExit
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)
    for k, v in res.items():
        if isinstance(v, dict):
            print(k, {a: round(b, 3) if isinstance(b, float) else b for a, b in v.items()})
