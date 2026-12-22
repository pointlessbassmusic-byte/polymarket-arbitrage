"""Score OD-009 as registered (harness/register_2026_12_22b.py). Without --holdout only 2025 events are scored."""
import json, os, sys, time, urllib.parse
from statistics import mean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch, analyze
from analyze import chain, expiry, pick, at, ok, mid, clustered, stat
from analyze_otm import close_on
from datetime import date


def bars(adj):
    p = os.path.join(fetch.DATA, f"uni_bars_{adj}.json")
    if not os.path.exists(p):
        out, tok = {}, None
        while True:
            q = dict(symbols=",".join(fetch.UNIVERSE), timeframe="1Day", start="2025-01-01", end="2026-12-18", feed="sip",
                     adjustment=adj, limit=10000)
            if tok:
                q["page_token"] = tok
            time.sleep(1.3)
            d = fetch._get("https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q),
                           {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
            for s, bs in d["bars"].items():
                out.setdefault(s, {}).update({b["t"][:10]: b["c"] for b in bs})
            tok = d.get("next_page_token")
            if not tok:
                break
        json.dump(out, open(p, "w"))
    return json.load(open(p))


def run(ev, year, raw, adj):
    rows, skip = [], {}

    def sk(k):
        skip[k] = skip.get(k, 0) + 1
    for e in ev:
        if e["D"][:4] != year:
            continue
        cE = chain(e["sym"], e["E"])
        if not cE:
            sk("no chain"); continue
        exp = expiry(cE, e["X"], 2)
        if not exp:
            sk("no expiry"); continue
        if exp > "2026-12-18":
            sk("expiry after 2026-12-18"); continue
        c0 = pick(cE, exp, "C", 0.50)
        p0 = at(cE, exp, c0[1], "P") if c0 else None
        cw = pick(cE, exp, "C", 0.20, lo=c0[1]) if c0 else None
        pw = pick(cE, exp, "P", -0.20, hi=c0[1]) if c0 else None
        why = ok(c0, p0, cw, pw)
        if why:
            sk(why); continue
        r_, a_ = raw[e["sym"]], adj[e["sym"]]
        S, SE = close_on(r_, exp), r_.get(e["E"])
        if S is None or SE is None:
            sk("no close"); continue
        xd = max(d for d in r_ if d <= exp)
        if abs((r_[e["E"]] / a_[e["E"]]) / (r_[xd] / a_[xd]) - 1) > 0.01:
            sk("split between entry and expiry"); continue
        k0, kc, kp = c0[1], cw[1], pw[1]
        owed = min(max(S - k0, 0), kc - k0) + min(max(k0 - S, 0), k0 - kp)
        width = max(kc - k0, k0 - kp)
        cr = c0[3] + p0[3] - cw[4] - pw[4]
        crm = mid(c0) + mid(p0) - mid(cw) - mid(pw)
        db = c0[4] + p0[4] - cw[3] - pw[3]
        row = dict(sym=e["sym"], E=e["E"], exp=exp, days=(date.fromisoformat(exp) - date.fromisoformat(e["E"])).days,
                   move=abs(S / SE - 1), credit_mid=crm, width=width)
        if cr <= 0 or width - cr <= 0:
            sk("short: credit <= 0 or max loss <= 0")
        else:
            row["short"] = (100 * (cr - owed) - 0.20) / (100 * (width - cr))
            row["cost_share"] = 1 - cr / crm if crm > 0 else None
        if crm > 0 and width - crm > 0:
            row["short_mid"] = (crm - owed) / (width - crm)
            row["long_mid"] = (owed - crm) / crm
        if db > 0:
            row["long"] = (100 * (owed - db) - 0.20) / (100 * db)
        rows.append(row)
    res = {"events_scored": len(rows), "skipped": skip}
    for k in ("short", "short_mid", "long", "long_mid"):
        xs = [r for r in rows if k in r]
        res[k] = clustered(xs, "E", k)
        res[k].update(events=len(xs), win_rate=round(mean(1 if r[k] > 0 else 0 for r in xs), 3) if xs else None,
                      worst=round(min(r[k] for r in xs), 2) if xs else None, event_level=stat([r[k] for r in xs]))
    cs = [r["cost_share"] for r in rows if r.get("cost_share") is not None]
    res.update(entry_cost_share_of_mid_credit=round(mean(cs), 3), mean_days_to_expiry=round(mean(r["days"] for r in rows), 1),
               mean_abs_move_entry_to_expiry=round(mean(r["move"] for r in rows), 4),
               mean_mid_credit_share_of_width=round(mean(r["credit_mid"] / r["width"] for r in rows), 3))
    return res


if __name__ == "__main__":
    b = fetch.spy_bars(); sessions = [x["t"][:10] for x in b]
    ev, _ = fetch.events(sessions, fetch.earnings())
    raw, adj = bars("raw"), bars("split")
    out = {"fit 2025": run(ev, "2025", raw, adj)}
    if "--holdout" in sys.argv:
        out["hold-out 2026"] = run(ev, "2026", raw, adj)
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(fetch.HERE, "reports", "od009_" + ("holdout" if "--holdout" in sys.argv else "fit") + ".json"), "w"), indent=1)
