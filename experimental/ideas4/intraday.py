"""Program 4 shared loader and helpers (PROGRAM.md rule 6)."""
import datetime as dt, gzip, json, math, os, sys
from zoneinfo import ZoneInfo
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lib4 import *   # noqa: F401,F403  (record, welch, p_from_t, cluster_t, ols_slope_t, EXP)
ROOT = os.path.dirname(EXP); ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
END = dt.date(2026, 11, 30); rows = []
_cache = {}


def bars(sym):
    """{date: {"HH:MM": (open, close, volume)}} in New York time, bar start."""
    if sym not in _cache:
        out = {}
        for l in gzip.open(os.path.join(HERE, "data", f"alpaca_30m_{sym}.jsonl.gz"), "rt"):
            b = json.loads(l)
            t = dt.datetime.strptime(b["t"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).astimezone(ET)
            if t.date() <= END and b["o"] > 0 and b["c"] > 0:
                out.setdefault(t.date(), {})[t.strftime("%H:%M")] = (b["o"], b["c"], b["v"])
        _cache[sym] = out
    return _cache[sym]


def early_close(d):
    """NYSE 13:00 closes by rule: the day after Thanksgiving; 24 December and 3 July when the session is a weekday
    and the next day is a weekday holiday. (After-hours prints give half days a 15:30 bar, so the bar test alone
    does not drop them.)"""
    if d.month == 11 and d.weekday() == 4 and 23 <= d.day <= 29:
        return True
    if (d.month, d.day) == (12, 24) and d.weekday() <= 3:
        return True
    return (d.month, d.day) == (7, 3) and d.weekday() <= 3


def full(sym):
    """sorted full sessions (a 09:30 and a 15:30 bar, not an early close)."""
    return sorted(d for d, b in bars(sym).items() if "09:30" in b and "15:30" in b and not early_close(d))


def at(sym, d, T):
    """price at time T: open of the T bar; if that half hour did not trade, the close of the latest earlier bar that day."""
    b = bars(sym).get(d)
    if not b:
        return None
    if T in b:
        return b[T][0]
    e = [k for k in b if k < T]
    return b[max(e)][1] if e else None


def c16(sym, d):
    return bars(sym)[d]["15:30"][1]


def mt(x):
    x = np.asarray(x, float); assert len(x) > 2
    return float(x.mean()), float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))), len(x)


def wt(a, b):
    assert len(a) > 2 and len(b) > 2
    d, t = welch(a, b); return d, t, len(a)


def three(rid, idea, A, B, C, extra=None):
    """A, B, C = (stat, t, n), each already signed so that the claimed direction is positive."""
    ok = bool(A[1] >= 2 and B[1] >= 1 and C[1] >= 1)
    r = {"id": rid, "idea": idea, "stat": f"A {A[0]:+.2f} t {A[1]:+.2f} n {A[2]} | B {B[0]:+.2f} t {B[1]:+.2f} n {B[2]} | C {C[0]:+.2f} t {C[1]:+.2f} n {C[2]}",
         "p": p_from_t(A[1]), "p_B": p_from_t(B[1]), "p_C": p_from_t(C[1]), "own_pass": ok}
    if extra:
        r["reported"] = extra
    rows.append(r)


def arch(n):
    return [json.loads(l) for l in gzip.open(os.path.join(ROOT, "mandel/archive/data", n + ".jsonl.gz"), "rt")]


def events(kind):
    lo = dt.date(2016, 1, 4)
    if kind == "fomc":
        ds = [dt.date.fromisoformat(x["value"]["decision_day"]) for x in arch("fomc-meetings") if x["value"].get("scheduled")]
    else:
        ds = [dt.date.fromisoformat(x["value"]["day"]) for x in arch("macro-release-" + kind)
              if (x["value"].get("days_since_previous") or 99) >= 20]
    return sorted(d for d in set(ds) if lo <= d <= END)


def finish(batch):
    a = record(batch, rows)
    for r in rows:
        print(r["id"], r["idea"][:70], "|", r["stat"], f"| p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail")
        if r.get("reported"):
            print("     reported:", r["reported"])
    print("program 4 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
