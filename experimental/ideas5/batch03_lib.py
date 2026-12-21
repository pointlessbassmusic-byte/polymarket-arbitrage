"""Batch 3's breakout functions, copied unchanged from batch03.py so batch 4 can reuse them without re-running batch 3."""
from intraday5 import *   # noqa
import datetime as dt, gzip, json
bp = 1e4; Y21 = dt.date(2021, 1, 1)
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
SLOTS = [f"{h:02d}:{m:02d}" for h in range(9, 16) for m in (0, 30)][1:]   # 09:30 .. 15:30
_hl = {}


def hl(sym):
    """{date: {slot: (o, h, l, c)}} for full sessions (rule 6), with the prior full session's close under 'prev'."""
    if sym not in _hl:
        raw = {}
        for l in gzip.open(os.path.join(D, f"alpaca_30mhl_{sym}.jsonl.gz"), "rt"):
            b = json.loads(l); t = dt.datetime.strptime(b["t"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).astimezone(ET)
            k = t.strftime("%H:%M")
            if k in SLOTS and t.date() <= END:
                raw.setdefault(t.date(), {})[k] = (b["o"], b["h"], b["l"], b["c"])
        ds = sorted(d for d, x in raw.items() if "09:30" in x and "15:30" in x and not early_close(d))
        out = {}
        for d0, d in zip(ds[:-1], ds[1:]):
            out[d] = dict(raw[d]); out[d]["prev"] = raw[d0]["15:30"][3]
        _hl[sym] = out
    return _hl[sym]


def breakout(sym, nbars=1, fade=False):
    """{d: (direction, return bp)}; plus counts."""
    out, both, none = {}, 0, 0
    for d, x in hl(sym).items():
        rb = [x[s] for s in SLOTS[:nbars] if s in x]
        if len(rb) < nbars:
            continue
        hi, lo = max(b[1] for b in rb), min(b[2] for b in rb); c16_ = x["15:30"][3]; hit = None
        for s in SLOTS[nbars:]:
            if s not in x:
                continue
            o, h, l, c = x[s]; up, dn = h > hi, l < lo
            if up and dn:
                hit = "both"; break
            if up or dn:
                sgn = 1 if up else -1; lvl = hi if up else lo
                entry = o if (up and o > hi) or (dn and o < lo) else lvl
                if fade:
                    hit = (-sgn, -sgn * (c16_ / c - 1) * bp) if (lo <= c <= hi and s != "15:30") else "held"
                else:
                    hit = (sgn, sgn * (c16_ / entry - 1) * bp)
                break
        if hit == "both":
            both += 1
        elif hit is None:
            none += 1
        elif hit != "held":
            out[d] = hit
    return out, both, none


def part(x, lo=None, hi=None, cost=0.0):
    return mt([r - cost for d, (s, r) in x.items() if (lo is None or d >= lo) and (hi is None or d < hi)])
fmt = lambda x: f"{x[0]:+.2f} bp, t {x[1]:+.2f}, n {x[2]}"


def legs(x):
    return f"longs {fmt(mt([r for s, r in x.values() if s > 0]))}; shorts {fmt(mt([r for s, r in x.values() if s < 0]))}"


