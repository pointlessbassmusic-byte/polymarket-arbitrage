"""SDT-001 post-final carry. See prereg/SDT-001_post_final_carry.md.

Population and tail from Gamma /markets (moneyline, by league tag), post-final
tape from Data API v2. Output: data/post_final/summary.json and a printed table.
"""
from __future__ import annotations

import json
import statistics
from concurrent.futures import ThreadPoolExecutor

import espn
from common import DATA, GAMMA, SOCCER, US_TAKER, fee_rate, get_json, iso_ts, jlist, taker_fee, trades_back_to

TAGS = {"nba": 745, "nfl": 450, "nhl": 899, "epl": 82, "lal": 780, "bun": 1494, "sea": 101962,
        "fl1": 102070, "ucl": 100977}
POP = ("2026-11-21", "2026-12-20")
TAIL = ("2026-09-01", "2026-12-20")
LAGS = (60, 180, 600)


def moneylines(league: str) -> list[dict]:
    out, offset = [], 0
    while True:
        rows = get_json(f"{GAMMA}/markets", {"closed": "true", "sports_market_types": "moneyline",
                                              "tag_id": TAGS[league], "limit": 100, "offset": offset,
                                              "end_date_min": "2026-08-25T00:00:00Z"}, cache="gamma_ml")
        if not rows:
            break
        for m in rows:
            ev = (m.get("events") or [{}])[0]
            if not str(ev.get("slug", "")).startswith(league + "-"):
                continue
            start = (m.get("gameStartTime") or "").replace(" ", "T")[:10]
            if TAIL[0] <= start < TAIL[1]:
                out.append(m)
        offset += 100
        if len(rows) < 100:
            break
    return out


def decided(league: str, m: dict) -> tuple[int | None, str]:
    """Index of the decided outcome token from the event score; (None, why) if unreadable."""
    ev = (m.get("events") or [{}])[0]
    score = str(ev.get("score") or "")
    outs = jlist(m.get("outcomes"))
    try:
        a, b = (int(x) for x in score.split("-")[:2])
    except ValueError:
        return None, "no score"
    if not ev.get("finishedTimestamp") or len(outs) != 2:
        return None, "no final stamp"
    if league in SOCCER:
        title = str(ev.get("title") or "")
        if " vs. " not in title or outs != ["Yes", "No"]:
            return None, "soccer shape"
        home, away = (s.strip() for s in title.split(" vs. ", 1))
        g = str(m.get("groupItemTitle") or "")
        if g.startswith("Draw"):
            return (0 if a == b else 1), ""
        if g == home:
            return (0 if a > b else 1), ""
        if g == away:
            return (0 if b > a else 1), ""
        return None, "soccer side"
    if a == b:
        return None, "tied score"
    return (0 if a > b else 1), ""


def resolution(m: dict) -> list[float] | None:
    try:
        p = [float(x) for x in jlist(m.get("outcomePrices"))]
        return p if len(p) == 2 else None
    except ValueError:
        return None


def study() -> dict:
    rows, unread = [], {}
    for league in TAGS:
        for m in moneylines(league):
            ev = (m.get("events") or [{}])[0]
            idx, why = decided(league, m)
            res = resolution(m)
            if idx is None or res is None:
                unread[why or "no resolution"] = unread.get(why or "no resolution", 0) + 1
                continue
            fin, closed = iso_ts(ev.get("finishedTimestamp")), iso_ts(m.get("closedTime"))
            start = (m.get("gameStartTime") or "").replace(" ", "T")[:10]
            rows.append({"league": league, "game": ev.get("slug"), "cond": m["conditionId"], "idx": idx,
                         "token": jlist(m.get("clobTokenIds"))[idx], "res": res, "payout": res[idx],
                         "fin": fin, "closed": closed, "rate": fee_rate(m), "start": start,
                         "q": m.get("question"), "outs": jlist(m.get("outcomes")),
                         "start_ts": iso_ts(m.get("gameStartTime")),
                         "pop": POP[0] <= start < POP[1] and closed is not None and fin is not None and closed > fin})
    tail_n = len(rows)
    losses = [r for r in rows if r["payout"] != 1.0]
    pop = [r for r in rows if r["pop"]]

    def tape(r):
        t, ok = trades_back_to(r["cond"], r["fin"], max_pages=30)
        return r["cond"], t, ok
    with ThreadPoolExecutor(3) as ex:
        tapes = {c: (t, ok) for c, t, ok in ex.map(tape, pop)}
    short = sum(1 for c, (t, ok) in tapes.items() if not ok)
    pop = [r for r in pop if tapes[r["cond"]][1]]
    games = {r["game"] for r in pop}
    out = {"population_markets": len(pop), "population_games": len(games), "tape_walk_short": short,
           "tail_markets": tail_n, "tail_losses": len(losses), "unreadable": unread,
           "tail_loss_rows": [{k: r[k] for k in ("league", "game", "q", "outs", "idx", "res", "start")} for r in losses],
           "by_league_games": {}, "lags": {}}
    for lg in TAGS:
        out["by_league_games"][lg] = len({r["game"] for r in pop if r["league"] == lg})
    gaps = [(r["closed"] - r["fin"]) / 60 for r in pop]
    out["final_to_close_min"] = {"median": statistics.median(gaps), "p90": sorted(gaps)[int(0.9 * len(gaps))],
                                 "max": max(gaps), "min": min(gaps)}
    u95 = 3.0 / tail_n if not losses else clopper_upper(len(losses), tail_n)
    out["u95"] = u95
    for lag in LAGS:
        per_game, stake, win_main, win_us, sz_p, prints = {}, 0.0, 0.0, 0.0, 0.0, 0
        real = 0.0
        hist = {}
        for r in pop:
            for t in tapes[r["cond"]][0]:
                ts, p, s = int(t["timestamp"]), float(t["price"]), float(t["size"])
                if t["side"] != "BUY" or str(t["token_id"]) != str(r["token"]):
                    continue
                if not (r["fin"] + lag <= ts < r["closed"]) or not (0.90 <= p <= 0.999):
                    continue
                prints += 1
                stake += s * p
                sz_p += s
                win_main += s * (1 - p - taker_fee(p, r["rate"]))
                win_us += s * (1 - p - taker_fee(p, US_TAKER))
                real += s * (r["payout"] - p - taker_fee(p, US_TAKER))
                per_game[r["game"]] = per_game.get(r["game"], 0.0) + s * p
                b = "0.999" if p >= 0.999 else "0.99-0.998" if p >= 0.99 else "0.97-0.99" if p >= 0.97 else "0.90-0.97"
                hist[b] = hist.get(b, 0.0) + s * p
        caps = sorted(per_game.values())
        e_main = win_main / stake if stake else float("nan")
        e_us = win_us / stake if stake else float("nan")
        out["lags"][lag] = {
            "prints": prints, "games_with_print": len(caps), "share_games": len(caps) / max(1, len(games)),
            "mean_ask": stake / sz_p if sz_p else None, "notional_total": stake,
            "notional_by_price": hist,
            "cap_median": statistics.median(caps) if caps else 0.0,
            "cap_p75": caps[int(0.75 * len(caps))] if caps else 0.0,
            "e_gross_main": e_main, "e_gross_us": e_us,
            "net_main": e_main - u95 * (1 + e_main), "net_us": e_us - u95 * (1 + e_us),
            "realised_us_per_dollar": real / stake if stake else None}
    out["espn_control"] = espn_control([r for r in pop if r["league"] == "nba"][:30])
    return out


def clopper_upper(k: int, n: int, alpha: float = 0.05) -> float:
    """One-sided upper bound on a binomial rate, by bisection on the CDF."""
    from math import comb

    def cdf(p):
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if cdf(mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def espn_control(rows: list[dict]) -> dict:
    diffs = []
    for r in rows:
        try:
            ev = espn.find_event("nba", r["start_ts"], r["outs"])
            if ev is None:
                continue
            pl = espn.plays("nba", ev["id"])
            if pl:
                diffs.append(r["fin"] - pl[-1]["ts"])
        except Exception:  # noqa: BLE001
            continue
    if not diffs:
        return {"n": 0}
    return {"n": len(diffs), "median_s": statistics.median(diffs), "min_s": min(diffs), "max_s": max(diffs)}


if __name__ == "__main__":
    res = study()
    (DATA / "post_final").mkdir(parents=True, exist_ok=True)
    (DATA / "post_final" / "summary.json").write_text(json.dumps(res, indent=1))
    slim = {k: v for k, v in res.items() if k != "tail_loss_rows"}
    print(json.dumps(slim, indent=1))
    for r in res["tail_loss_rows"][:40]:
        print("LOSS", r)
