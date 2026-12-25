"""Batch 33, 2026-12-25: T-1062, whether night prints have entered the daily opens our overnight arms are scored on."""

from __future__ import annotations

from collections import Counter

from mandel.data.night_open_check import SINCE
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch6_surf import _out

NAME = "night-open-check-2026-12-25"


def read(rows: list) -> dict:
    new, old = [r for r in rows if r["day"] >= SINCE], [r for r in rows if r["day"] < SINCE]
    far = lambda x: 100 * sum(abs(r["y_a"]) > 5 for r in x) / len(x)
    out = lambda x: 100 * sum(r["hi"] > 5 or r["lo"] < -5 for r in x if "hi" in r) / max(1, sum("hi" in r for r in x))
    inf = [r for r in new if abs(r.get("f_a", 0)) > 10]
    sig = [r for r in inf if abs(r["y_f"]) <= 1 and abs(r["y_a"]) > 5]
    return {"n_new": len(new), "n_old": len(old), "informative": len(inf), "signature": len(sig), "signature_pct": 100 * len(sig) / max(1, len(inf)),
            "open_off_5bp_new_pct": far(new), "open_off_5bp_old_pct": far(old), "range_off_5bp_new_pct": out(new), "range_off_5bp_old_pct": out(old),
            "open_off_by_fund_new": dict(Counter(r["fund"] for r in new if abs(r["y_a"]) > 5).most_common()), "sessions_new": len({r["day"] for r in new})}


def b33_night_opens(archive):
    miss = _need(archive, [NAME])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", "not archived (rule 9)")
    v = read([r["value"] for r in archive.load(NAME)])
    enough = v["informative"] >= 60 and v["n_new"] >= 200
    ok = v["signature_pct"] <= 1 and v["open_off_5bp_new_pct"] - v["open_off_5bp_old_pct"] <= 5
    return _out(v, v["n_new"], "inconclusive" if not enough else "supported" if ok else "not_supported",
                f"{v['signature']} of {v['informative']} informative fund-sessions had the first night trade as Yahoo's open; opens more than 5 bp from the listing exchange's cross {v['open_off_5bp_new_pct']:.1f}% "
                f"of the time since {SINCE} against {v['open_off_5bp_old_pct']:.1f}% before; highs and lows outside the regular session {v['range_off_5bp_new_pct']:.1f}%. QQQM's Yahoo open was off by more than 5 bp on "
                f"{v['open_off_by_fund_new'].get('QQQM', 0)} of {v['sessions_new']} sessions, a Yahoo fault older than the night prints. First read; Yahoo is refetched after five sessions")


HARNESSES = {"b33_night_opens": b33_night_opens}
THEORY_MAP = {"T-1062": "b33_night_opens"}
BUNDLES = {"b33_night_opens": [NAME]}
