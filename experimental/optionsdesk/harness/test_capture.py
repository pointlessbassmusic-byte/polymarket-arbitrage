"""Offline checks of capture.py and summarise.py: no network, nothing written outside a temporary directory.
    python harness/test_capture.py"""
import contextlib, io, json, os, sys, tempfile
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capture as C, summarise as S

# closing prices
assert S.closing([0, 0.05], "ask") == 0.05 and S.closing([0, 0.05], "bid") == 0 and S.closing([0, 0.05], "mid") == 0.025
assert S.closing([7.05, 7.1], "ask") == 7.1 and S.closing([0, 0], "ask") is None and S.closing(None, "ask") is None
assert S.closing([None, 0.05], "bid") == 0 and S.closing([2, 1], "ask") is None

# early close and stale quotes
ny = lambda s: datetime.fromisoformat(s).replace(tzinfo=C.NY)
assert C.after_early_close(ny("2026-12-24T15:31")) and not C.after_early_close(ny("2026-12-24T12:31"))
assert not C.after_early_close(ny("2026-12-28T15:31"))
q = lambda t: {"X": [1, 1.1, 1, 1, t]}
assert not C.stale(q("2026-12-28T20:31:00.123Z"), ny("2026-12-28T15:31")) and C.stale(q("2026-12-28T18:15:00Z"), ny("2026-12-28T15:31"))
assert C.stale({}, ny("2026-12-28T15:31"))

with tempfile.TemporaryDirectory() as tmp:
    os.makedirs(os.path.join(tmp, "forward"))
    f = os.path.join(tmp, "forward", "captures.jsonl")
    old = {"day": "2027-01-04", "slot": "1530", "spy": 700, "A": {"sym": "SPY270111C00700000"},
           "B": {"short": "SPY270111P00686000", "long": "SPY270111P00672000"},
           "straddle": {"call": "SPY270105C00700000", "put": "SPY270105P00700000"}}
    open(f, "w").write(json.dumps(old) + "\n")
    C.HERE, S.OUT = tmp, f

    # a held strike that left the window is asked for by name; an early-close or stale run makes no file
    asked = []
    def fake(path, **p):
        asked.append((path, p))
        if "stocks" in path:
            return {s: {"latestTrade": {"p": x, "t": NOW.astimezone(C.ZoneInfo("UTC")).isoformat()}, "dailyBar": {"h": x + 1, "l": x - 1}}
                    for s, x in (("SPY", 720.0), ("USO", 130.0))}
        ks = p["symbols"].split(",") if "symbols" in p else ["SPY270111P00686000", "SPY270111C00700000"] if path.endswith("SPY") else []
        return {"snapshots": {k: {"latestQuote": {"bp": 0, "ap": 0.02, "bs": 0, "as": 5, "t": QT}} for k in ks}}
    C.get = fake
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None): return NOW
    C.datetime = Clock
    def run(now, qt):
        global NOW, QT
        NOW, QT = ny(now), qt
        asked.clear()
        with contextlib.redirect_stdout(io.StringIO()) as o:
            C.main()
        return o.getvalue()
    assert "nothing done" in run("2026-12-24T15:31", "2026-12-24T18:15:00Z") and not asked
    assert "nothing done" in run("2027-01-05T15:31", "2027-01-05T18:15:00Z")
    assert not os.path.exists(os.path.join(tmp, "data", "capture", "2027-01-05_1530.json"))
    run("2027-01-05T15:31", "2027-01-05T20:31:00Z")
    named = [p["symbols"] for _, p in asked if "symbols" in p and p.get("feed") == "indicative"]
    assert any("SPY270111P00672000" in s for s in named), named

    # summary keeps the losing day
    with contextlib.redirect_stdout(io.StringIO()) as o:
        S.main(os.path.join(tmp, "data", "capture", "2027-01-05_1530.json"), show=True)
    c = json.loads(o.getvalue())["closes_of"]
    assert c["A_close_quote"] == 0 and c["B_debit_quote"] == 0.02, c
print("all checks pass")
