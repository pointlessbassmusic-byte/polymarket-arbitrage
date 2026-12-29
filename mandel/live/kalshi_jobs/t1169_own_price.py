"""T-1169 job: does buying the side a coin's own move points to pay at Kalshi's ask, after the fee, on two months T-1140 never read?

    job(reader, out_dir)     GET only, through the signed read-only reader; stops on Refused. No order, no key handling.

Needs t1140_own_move.py and t1139_gap_rule.py with their companions, t1169_moves.json, and PS-039's list of markets in out_dir/raw/ps039.
T-1140 found on January to October that at minute 3 the result beats the mid by 0.03086 a unit of the coin's own move and 0.01643 a unit of
the peers' (z, its volatility units). Those two numbers are frozen here. BTC, ETH and SOL windows opening 2026-10-28 to 12-26, outside runs
of three, book two-sided and 3c wide or less at the candle that ends at minute 3: edge = 0.03086 own + 0.01643 common; the side is its sign;
buy when |edge| less (ask - mid) less the taker fee is above zero. Held to settlement.
Judged: 100 x (won) less ask less fee, cents, one row a purchase, t the smaller of window and day clustering. Bar: mean above zero with t of
2.0 or more, 400 purchases, both halves above zero. Beside it: the same purchases at the ask one minute later, the two slopes on the new
months, each coin, and the same rule on January to October, which the slopes were fitted on and which therefore proves nothing.
Prices: batch reads after the venue's cutoff (about 550), single reads before it. Raw prices stay in out_dir/raw/t1169.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import t1140_own_move as M

G, P, L = M.G, M.G.P, M.G.L
COINS, STEP, OWN, COMMON, LOOK, MIN_N = G.COINS, G.STEP, 0.03086, 0.01643, 3, 400
T0 = int(datetime(2026, 10, 28, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 27, tzinfo=timezone.utc).timestamp())
MOVES = Path(__file__).parent / "t1169_moves.json"


def load_moves(f=None):
    j = json.loads((f or MOVES).read_text())
    if j["t0"] != T0 or j["t1"] != T1 or j["step"] != STEP or tuple(j["looks"]) != G.LOOKS or j["unit"] != 0.05:
        raise ValueError("t1169_moves.json is not the registered one")
    return {(c, m): [(x - 128) * 0.05 if x else None for x in bytes.fromhex(j["codes"][c])[i::3]] for c in COINS for i, m in enumerate(G.LOOKS)}


def part(Z, t0, c, t):
    i = (t - t0) // STEP
    z = {x: Z[(x, LOOK)][i] if 0 <= i < len(Z[(x, LOOK)]) else None for x in COINS}
    if None in z.values():
        return None
    common = sum(z[x] for x in COINS if x != c) / 2
    return z[c] - common, common


def rows(W, Q, Z, t0):
    """Every coin-window with a price; `net` only where the rule buys."""
    out = []
    for (c, t), q in Q.items():
        p, w, z = G.mid(q, LOOK), W.get((c, t)), part(Z, t0, c, t)
        if p is None or w is None or z is None or G.in_run(W, c, t) is not False:
            continue
        r = dict(c=c, t=t, p=p, up=w[1], own=z[0], common=z[1])
        edge = OWN * z[0] + COMMON * z[1]
        ask = lambda k: k and k[0] is not None and k[1] is not None and (k[1] if edge > 0 else 1 - k[0])
        a, later = ask(q[LOOK]), ask(q.get(LOOK + 1))
        half = a - (p if edge > 0 else 1 - p)
        if abs(edge) - half - P.fee(a) > 0:
            win = int(w[1] == int(edge > 0))
            r.update(ask=a, win=win, net=win - a - P.fee(a), over=win - a + half, said=abs(edge) - half - P.fee(a), late=win - later - P.fee(later) if later and 0 < later < 1 else None)
        out.append(r)
    return out


def score(R, t0, t1):
    B, half = [r for r in R if "net" in r], (t0 + t1) // 2
    f = lambda x, k="net": G.two([(r[k], r["t"]) for r in x if r[k] is not None])
    a, h = f(B), [f([r for r in B if (r["t"] < half) == x]) for x in (True, False)]
    mean = lambda k: round(sum(r[k] for r in B) / len(B), 4) if B else None
    out = dict(coin_windows=len(R), judged=a, first_half=h[0], second_half=h[1], expected_c=round(100 * mean("said"), 3) if B else None, won=mean("win"), ask=mean("ask"), over_the_mid=f(B, "over"),
               at_the_ask_a_minute_later=f(B, "late"), by_coin={c: f([r for r in B if r["c"] == c]) for c in COINS}, slopes=M.fit(R, lambda r: r["up"] - r["p"]))
    ok = a.get("mean_c", -9) > 0 and (a.get("t") or 0) >= 2.0 and all(x.get("mean_c", -9) > 0 for x in h)
    out["VERDICT"] = "TOO FEW" if a["n"] < MIN_N else "PASS" if ok else "NOT SUPPORTED"
    return out


def got(ks, t):
    out = {}
    for k in ks or []:
        m, r = divmod(k["end_period_ts"] - t, 60)
        if r == 0 and LOOK <= m <= LOOK + 1:
            out[m] = [P.px(k.get("yes_bid")), P.px(k.get("yes_ask"))]
    return out


def batch(c, hs, W):
    j = c.get("/markets/candlesticks", dict(market_tickers=",".join(W[h][0] for h in hs), start_ts=hs[0][1] + 180, end_ts=hs[-1][1] + 240, period_interval=1))
    k = {m.get("market_ticker"): m.get("candlesticks") for m in j.get("markets") or []}
    return [got(k.get(W[h][0]), h[1]) for h in hs]


def one(c, h, W):
    j = c.get(f"/historical/markets/{W[h][0]}/candlesticks", dict(start_ts=h[1] + 180, end_ts=h[1] + 240, period_interval=1))
    return got(j.get("candlesticks"), h[1])


def job(reader, out_dir):
    out_dir = Path(out_dir)
    raw = out_dir / "raw" / "t1169"
    raw.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    sf, cf = raw / "state.json", raw / "prices.jsonl"
    st = json.loads(sf.read_text()) if sf.exists() else dict(k=0, failed={})
    Z, c, status, want = load_moves(), G.Reads(reader, st), "complete", []
    W, old = G.stored(out_dir)
    Q = {(r["c"], r["t"]): {int(m): v for m, v in r["q"].items()} for r in L.lines(cf)}
    want = sorted((h for h in W if T0 <= h[1] < T1 and G.in_run(W, *h) is False and part(Z, T0, *h)), key=lambda h: (h[1], h[0]))
    try:
        now = P.ts(c.get("/historical/cutoff")["market_settled_ts"])
        todo, i = [h for h in want if h not in Q], 0
        with cf.open("a") as f:
            while i < len(todo):
                hs = [todo[i]]
                if hs[0][1] >= now:
                    while i + len(hs) < len(todo) and todo[i + len(hs)][1] - hs[0][1] <= 10 * STEP:
                        hs.append(todo[i + len(hs)])
                i += len(hs)
                ok, qs = L.tried((lambda: batch(c, hs, W)) if hs[0][1] >= now else (lambda: [one(c, hs[0], W)]), st)
                if not ok:
                    raise P.Budget("a price read failed three times: " + st["last_error"])
                for h, q in zip(hs, qs):
                    Q[h] = q
                    f.write(json.dumps(dict(c=h[0], t=h[1], q=q)) + "\n")
                f.flush()
    except P.Budget as e:
        status = str(e) or "stopped at a call bound; rerun to resume"
    except Exception as e:
        if type(e).__name__ not in ("Refused", "ValueError"):
            raise
        status = "stopped: " + (type(e).__name__ + " " + str(e))[:160]
    finally:
        sf.write_text(json.dumps(st))
    empty = sum(not Q.get(h) for h in want)
    if status == "complete" and empty > 0.1 * len(want):
        status = f"stopped: {empty} of {len(want)} windows have no price, more than one in ten"
    out = dict(test="T-1169", status=status, calls_total=st["k"], windows_wanted=len(want), prices_read=sum(h in Q for h in want), without_a_price=empty, failed_reads=st["failed"], last_error=st.get("last_error"))
    if status == "complete":
        out["score"] = score(rows(W, {h: Q[h] for h in want}, Z, T0), T0, T1)
        out["january_to_october_fitted_on_so_no_proof"] = score(rows(W, old, M.load_moves(), G.T0), G.T0, G.T1)
        out["january_to_october_fitted_on_so_no_proof"].pop("VERDICT")
    (out_dir / "summary" / "t1169.json").write_text(json.dumps(out, indent=1))
    return out
