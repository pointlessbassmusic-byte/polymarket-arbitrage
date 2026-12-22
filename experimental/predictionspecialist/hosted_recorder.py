"""Hosted forward recorder of the prediction specialist (contract: deploy/recorder/README.md on claude/mandel-genesis).

    python -m experimental.predictionspecialist.hosted_recorder        (from the repository root; runs until stopped)

One process, public keyless reads only, no credential looked for, no order route. It writes only under
$MANDEL_REC_STATE. Standard library only.

What it records (all from https://gateway.polymarket.us unless said):
  crypto15   the public book of the live 15-minute Up/Down window of eight coins, once per 30 s copy, dated by the
             book's own transactTime (top five levels, last-trade fields). Feeds PS-016, PS-017, PS-021 and the
             forward reads of PS-014/015/019.
  windows    four minutes after each window closes: strike, settlement value and outcome of each coin's event.
  daily      the books of the daily markets with a liquidity incentive program (PS-010), each about every 90 s.
  coinbase   one read of the newest public trades for five coins one second before each window opens (PS-017),
             from https://api.exchange.coinbase.com.

Rate: never more than ONE gateway call a second (a single paced caller); about 45 a minute in steady state. Coinbase:
five calls per 15 minutes. A 429 or 403 backs off 5 minutes, doubling to an hour; a 5xx or network error backs off
one minute. Every backoff and every restart is written as a gap; nothing is filled in afterwards.

Files under $MANDEL_REC_STATE: <stream>-YYYYMMDD.jsonl (yesterday's files are gzipped at the day change),
summary.json (counts per stream and day, last write, gaps; a few kB). summary.json carries counts only: every test
fed by this record is scored once at its registered minimum by a scorer reviewed separately, so no running statistic
is published.
"""
import gzip
import json
import os
import shutil
import signal
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

G = "https://gateway.polymarket.us"
CB = "https://api.exchange.coinbase.com"
COINS = ["btc", "eth", "sol", "xrp", "doge", "bnb", "hype", "zec"]
CBP = {"btc": "BTC-USD", "eth": "ETH-USD", "sol": "SOL-USD", "xrp": "XRP-USD", "doge": "DOGE-USD"}
PROGS = {"crypto_btc_updown_1d": "btc_updown_1d", "crypto_alt_updown_1d": "alt_updown_1d", "metals_gold_updown_1d": "gold_updown_1d",
         "metals_silver_updown_1d": "silver_updown_1d", "energy_wti_up_down_1d": "wti_updown_1d", "energy_natgas_up_down_1d": "natgas_updown_1d",
         "crypto_btc_above_day": "btc_above_day", "crypto_alt_above_day": "alt_above_day"}
MIN_GAP = 1.05           # seconds between gateway calls
DAILY_PER_CYCLE = 13     # daily-pool books read in each 30 s cycle


class Rec:
    def __init__(self, state):
        self.state = Path(state)
        self.state.mkdir(parents=True, exist_ok=True)
        self.last_call, self.backoff, self.day = 0.0, 0, None
        sf = self.state / "summary.json"
        try:
            self.s = json.loads(sf.read_text())
        except Exception:
            self.s = dict(name="predictionspecialist", started=self.iso(time.time()), counts={}, errors={}, gaps=[], last_write=None)
        now = time.time()
        lw = self.s.get("last_write_ts")
        if lw and now - lw > 90:
            self.gap(lw, now, "restart")
        self.s["restarts"] = self.s.get("restarts", 0) + 1

    @staticmethod
    def iso(t):
        return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def gap(self, a, b, why):
        self.s["gaps"] = (self.s.get("gaps") or [])[-299:] + [dict(start=self.iso(a), end=self.iso(b), seconds=int(b - a), why=why)]

    def save(self):
        tmp = self.state / "summary.json.tmp"
        tmp.write_text(json.dumps(self.s, indent=1))
        tmp.replace(self.state / "summary.json")

    def write(self, stream, row):
        t = time.time()
        day = datetime.fromtimestamp(t, timezone.utc).strftime("%Y%m%d")
        if day != self.day:
            if self.day:
                self.rotate(day)
            self.day = day
        with (self.state / f"{stream}-{day}.jsonl").open("a") as f:
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
        c = self.s["counts"].setdefault(stream, {})
        c[day] = c.get(day, 0) + 1
        if len(c) > 45:                                    # keep the summary small: fold old days into a total
            old = sorted(k for k in c if k != "earlier")[0]
            c["earlier"] = c.get("earlier", 0) + c.pop(old)
        self.s["last_write"], self.s["last_write_ts"] = self.iso(t), t

    def rotate(self, today):
        for f in self.state.glob("*.jsonl"):
            if not f.name.endswith(f"-{today}.jsonl"):
                with f.open("rb") as a, gzip.open(str(f) + ".gz", "ab") as b:
                    shutil.copyfileobj(a, b)
                f.unlink()

    def get(self, url, timeout=6, gateway=True):
        """One paced GET. Returns the decoded JSON, or None after recording the error (and backing off when refused)."""
        if gateway:
            w = self.last_call + MIN_GAP - time.time()
            if w > 0:
                time.sleep(w)
            self.last_call = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "research-recorder/1.0", "Accept": "application/json"})
            j = json.load(urllib.request.urlopen(req, timeout=timeout))
            if gateway:
                self.backoff = 0
            return j
        except urllib.error.HTTPError as e:
            code = e.code
        except Exception as e:
            code = type(e).__name__
        self.s["errors"][str(code)] = self.s["errors"].get(str(code), 0) + 1
        if not gateway or code == 404:
            return None
        if code in (429, 403):
            self.backoff = min(3600, max(300, self.backoff * 2))
        elif not isinstance(code, int) or code >= 500:
            self.backoff = 60
        else:
            return None
        a = time.time()
        self.save()
        time.sleep(self.backoff)
        self.gap(a, time.time(), f"backoff after {code}")
        return None


def eslug(c, w):
    return datetime.fromtimestamp(w, timezone.utc).strftime(f"{c}-updown-15m-%Y-%m-%d-%H%Mz")


def mslug(c, w):
    return ("cpc" if c == "btc" else "cpc" + c) + "-" + eslug(c, w)


def levels(side, n=5):
    return [[x["px"]["value"], x["qty"]] for x in (side or [])[:n]]


def near(side, sign):
    if not side:
        return []
    best = float(side[0]["px"]["value"])
    return [[x["px"]["value"], x["qty"]] for x in side if sign * (best - float(x["px"]["value"])) <= 0.0801]


def daily_markets(r):
    out = []
    for q, n in (("updown-1d", 0), ("cpc-btc-above-day", 7), ("cpceth-eth-above-day", 5)):
        j = r.get(f"{G}/v1/incentives?page_size=100&statuses=active&query={q}", 8) or {}
        ms = []
        for x in j.get("programs", []):
            if x.get("instrumentState") != "INSTRUMENT_STATE_OPEN":
                continue
            pid = (x.get("timePeriods") or [{}])[0].get("programId", "")
            prog = next((v for k, v in PROGS.items() if pid.startswith(k)), None)
            if prog:
                ms.append((prog, x["marketSlug"]))
        if n:
            a = "btc" if "btc" in q else "eth"
            h = r.get(f"{G}/v1/asset-prices/history?assets=crypto:{a}&from={int(time.time()) - 20}&to=0&bucket=ASSET_PRICE_BUCKET_1S", 8) or {}
            cs = [k for s in h.get("series", []) for k in s.get("candles", [])]
            px = float(cs[-1]["close"]) if cs else None
            ms = [m for m in ms if m[1].rsplit("-", 1)[1].isdigit()]
            ms = sorted(ms, key=lambda m: abs(float(m[1].rsplit("-", 1)[1]) - px))[:n] if px else []
        out += ms
    return out


def main():
    r = Rec(os.environ["MANDEL_REC_STATE"])

    def stop(*_):
        r.save()
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, stop)
    daily, daily_at, di = [], 0.0, 0
    pending, cb_done, cycle = [], None, 0
    while True:
        t0 = time.time()
        w = int(t0 // 900) * 900
        if w + 900 not in [p[0] for p in pending]:
            pending.append((w + 900, w))                   # this window's close: read its events four minutes later
        for c in COINS:                                    # eight books, one per coin, once per 30 s copy
            md = (r.get(f"{G}/v1/markets/{mslug(c, w)}/book") or {}).get("marketData") or {}
            st = md.get("stats") or {}
            r.write("crypto15", dict(c=c, w=w, t=round(time.time(), 2), tt=md.get("transactTime"), b=levels(md.get("bids")), o=levels(md.get("offers")),
                                     ltp=(st.get("lastTradePx") or {}).get("value"), ltq=st.get("lastTradeQty"), ltt=st.get("lastTradeSetTime"),
                                     vol=st.get("sharesTraded"), oi=st.get("openInterest"), ok=bool(md)))
        if time.time() - daily_at > 600 and not w + 900 - time.time() < 45:
            new = daily_markets(r)
            daily, daily_at = (new or daily), time.time()
        nxt = w + 900
        soon = nxt - time.time() < 32                      # the last cycle before an open keeps clear of the open
        for _ in range(0 if soon else min(DAILY_PER_CYCLE, len(daily))):
            prog, slug = daily[di % len(daily)]
            di += 1
            md = (r.get(f"{G}/v1/markets/{slug}/book") or {}).get("marketData") or {}
            r.write("daily", dict(p=prog, m=slug, t=round(time.time(), 2), tt=md.get("transactTime"), b=near(md.get("bids"), 1), o=near(md.get("offers"), -1), ok=bool(md)))
            if time.time() - t0 > 24:
                break
        for close, w0 in [p for p in pending if time.time() >= p[0] + 240]:
            pending.remove((close, w0))
            for c in COINS:
                e = (r.get(f"{G}/v1/events/slug/{eslug(c, w0)}", 8) or {}).get("event") or {}
                mk = (e.get("markets") or [{}])[0]
                a = mk.get("assetPriceTerms") or {}
                r.write("windows", dict(c=c, w=w0, status=mk.get("status"), strike=(a.get("priceToBeat") or {}).get("value"),
                                        settle=(a.get("settlementPrice") or {}).get("value"), prices=mk.get("outcomePrices"), fee=mk.get("feeCoefficient")))
        if soon and cb_done != nxt and time.time() < nxt + 1:   # Coinbase trades at open - 1 s; skipped if already late
            time.sleep(max(0, nxt - 1.0 - time.time()))
            for c, p in CBP.items():
                tr = r.get(f"{CB}/products/{p}/trades?limit=1000", 5, gateway=False) or []
                r.write("coinbase", dict(c=c, w=nxt, t=round(time.time(), 2), tr=[[x["time"], x["side"], x["size"], x["price"]] for x in tr] if isinstance(tr, list) else []))
            cb_done = nxt
        cycle += 1
        r.s["daily_markets"] = len(daily)
        r.save()
        time.sleep(max(0, t0 + 30 - time.time()))


if __name__ == "__main__":
    main()
