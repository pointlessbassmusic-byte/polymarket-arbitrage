"""Hosted forward recorder of the prediction specialist (contract: deploy/recorder/README.md on claude/mandel-genesis).

    python -m experimental.predictionspecialist.hosted_recorder        (from the repository root; runs until stopped)

One process, public keyless reads only, no credential looked for, no order route. It writes only under
$MANDEL_REC_STATE. Standard library only.

What it records (all from https://gateway.polymarket.us unless said):
  crypto15   the public book of the live 15-minute Up/Down window of eight coins, once per 30 s copy, dated by the
             book's own transactTime (top five levels, last-trade fields). Feeds PS-016, PS-017, PS-021 and the
             forward reads of PS-014/015/019.
  windows    four minutes after each window closes: strike, settlement value and outcome of each coin's event.
  daily      the books of the 7 BTC and 5 ETH above-day strikes nearest the index that carry an incentive program
             (PS-010), each about every 90 s. The eight daily Up/Down pools are NOT read here: the installed
             mandel.recorders.pmus_pools already stores them every 30 s with full depth and transactTime.
  hourly     the books of the ten Up/Down markets with a small incentive pool (PS-008: BTC ETH SOL XRP, gold, silver,
             WTI and natural gas 1h; gold and silver 15m), once per 30 s copy; outcomes five minutes after expiry in
             hourly_outcomes. A market that does not answer (closed hours) is asked again after five minutes.
  coinbase   one read of the newest public trades for five coins one second before each window opens (PS-017),
             from https://api.exchange.coinbase.com.

Rate: never more than ONE gateway call a second (a single paced caller); about 45 a minute in steady state. Coinbase:
five calls per 15 minutes. Refusals are per host and saved in summary.json, so a restart does not shorten them: 401 or
403 stops that host for 24 hours; 429 for 5 minutes, doubling to an hour; a 5xx or network error for one minute. Every
stand-down and every restart is written as a gap; nothing is filled in afterwards. A failed or malformed read is
counted, is not written, and does not move last_write; last_good gives the last good row per stream.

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
from urllib.parse import urlsplit

G = "https://gateway.polymarket.us"
CB = "https://api.exchange.coinbase.com"
COINS = ["btc", "eth", "sol", "xrp", "doge", "bnb", "hype", "zec"]
CBP = {"btc": "BTC-USD", "eth": "ETH-USD", "sol": "SOL-USD", "xrp": "XRP-USD", "doge": "DOGE-USD"}
HOURLY = {"btc_updown_1h": ("cpc", "btc", "1h"), "eth_updown_1h": ("cpceth", "eth", "1h"), "sol_updown_1h": ("cpcsol", "sol", "1h"),
          "xrp_updown_1h": ("cpcxrp", "xrp", "1h"), "gold_updown_1h": ("cpausp", "gold", "1h"), "silver_updown_1h": ("cpagsp", "silver", "1h"),
          "wti_updown_1h": ("cpwtif", "wti", "1h"), "natgas_updown_1h": ("cpngf", "natgas", "1h"),
          "gold_updown_15m": ("cpausp", "gold", "15m"), "silver_updown_15m": ("cpagsp", "silver", "15m")}
MIN_GAP = 1.05           # seconds between gateway calls
DAILY_PER_CYCLE = 4      # above-day books read in each 30 s cycle, so each of the 12 about every 90 s
REFUSED_S = 24 * 3600    # a 401 or 403 stops that host for a day
clock, nap = time.time, time.sleep


def fetch(url, timeout):
    """One keyless GET -> decoded JSON. The only network call in this file (replaced in the offline tests)."""
    req = urllib.request.Request(url, headers={"User-Agent": "research-recorder/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return json.load(f)


class Rec:
    def __init__(self, state):
        self.state = Path(state)
        self.state.mkdir(parents=True, exist_ok=True)
        self.last_call, self.day = 0.0, None
        try:
            self.s = json.loads((self.state / "summary.json").read_text())
        except Exception:
            self.s = dict(name="predictionspecialist", started=self.iso(clock()))
        for k in ("counts", "failed", "malformed", "errors", "hosts", "last_good"):
            self.s.setdefault(k, {})                       # hosts: {host: {until, why, backoff}}, read back at start
        self.s.setdefault("gaps", [])
        now, lw = clock(), self.s.get("last_write_ts")
        if lw and now - lw > 90:
            self.gap(lw, now, "restart")
        self.s["restarts"] = self.s.get("restarts", 0) + 1

    @staticmethod
    def iso(t):
        return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def gap(self, a, b, why):
        self.s["gaps"] = self.s["gaps"][-299:] + [dict(start=self.iso(a), end=self.iso(b), seconds=int(b - a), why=why)]

    def save(self):
        tmp = self.state / "summary.json.tmp"
        tmp.write_text(json.dumps(self.s, indent=1))
        tmp.replace(self.state / "summary.json")

    def bump(self, table, stream):
        """One more event of this stream today; old days are folded into a total so the summary stays small."""
        day = self.iso(clock())[:10].replace("-", "")
        c = self.s[table].setdefault(stream, {})
        c[day] = c.get(day, 0) + 1
        if len(c) > 45:
            old = sorted(k for k in c if k != "earlier")[0]
            c["earlier"] = c.get("earlier", 0) + c.pop(old)

    def write(self, stream, row):
        """Append one GOOD row. last_write moves here and nowhere else."""
        t = clock()
        day = self.iso(t)[:10].replace("-", "")
        if day != self.day:
            self.rotate(day)
            self.day = day
        with (self.state / f"{stream}-{day}.jsonl").open("a") as f:
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
        self.bump("counts", stream)
        self.s["last_write"], self.s["last_write_ts"] = self.iso(t), t
        self.s["last_good"][stream] = self.iso(t)          # per stream: one live stream cannot hide a dead one

    def record(self, stream, url, parse, timeout=6):
        """Read, parse, write. A failed read is counted as failed, an unexpected shape as malformed; neither is
        written, neither moves last_write, and neither ends the process. A host that is stood down is not asked."""
        if self.down(url):
            return False
        j = self.get(url, timeout)
        if j is None:
            self.bump("failed", stream)
            return False
        try:
            row = parse(j)
        except Exception as e:
            self.bump("malformed", stream)
            self.s["last_malformed"] = f"{self.iso(clock())} {stream} {type(e).__name__}: {str(e)[:80]}"
            return False
        if not row:
            self.bump("failed", stream)                    # answered, but with nothing in it
            return False
        self.write(stream, row)
        return True

    def rotate(self, today):
        for f in self.state.glob("*.jsonl"):
            if not f.name.endswith(f"-{today}.jsonl"):
                with f.open("rb") as a, gzip.open(str(f) + ".gz", "ab") as b:
                    shutil.copyfileobj(a, b)
                f.unlink()

    def down(self, url):
        return clock() < (self.s["hosts"].get(urlsplit(url).hostname) or {}).get("until", 0)

    def stand_down(self, host, code):
        """401 and 403 are a refusal: 24 hours. 429: 5 minutes, doubling to an hour. 5xx or network: a minute.
        Saved at once, so a restart does not shorten it; logged as a gap with its planned end."""
        h = self.s["hosts"].setdefault(host, {})
        if code in (401, 403):
            secs = REFUSED_S
        elif code == 429:
            secs = h["backoff"] = min(3600, max(300, 2 * h.get("backoff", 0)))
        else:
            secs = 60
        now = clock()
        h.update(until=now + secs, until_iso=self.iso(now + secs), why=str(code))
        self.gap(now, now + secs, f"{host} stood down after {code}")
        self.save()

    def get(self, url, timeout=6):
        """One GET, never to a host that is stood down. Decoded JSON, or None after recording the error."""
        host = urlsplit(url).hostname
        if self.down(url):
            return None
        if host == urlsplit(G).hostname:
            w = self.last_call + MIN_GAP - clock()
            if w > 0:
                nap(w)
            self.last_call = clock()
        try:
            j = fetch(url, timeout)
            self.s["hosts"].get(host, {}).pop("backoff", None)
            return j
        except urllib.error.HTTPError as e:
            code = e.code
        except Exception as e:
            code = type(e).__name__
        self.s["errors"][f"{host} {code}"] = self.s["errors"].get(f"{host} {code}", 0) + 1
        if code in (401, 403, 429) or not isinstance(code, int) or code >= 500:
            self.stand_down(host, code)
        return None                                        # a 404 or other 4xx is only counted: that item is not there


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


def ladder(r):
    """The BTC and ETH above-day strikes nearest the index that carry an incentive program: [(prog, slug)].
    The index value only chooses strikes. Raises on an unexpected shape; the caller counts it."""
    out = []
    for q, asset, prog, n in (("cpc-btc-above-day", "btc", "btc_above_day", 7), ("cpceth-eth-above-day", "eth", "alt_above_day", 5)):
        j = r.get(f"{G}/v1/incentives?page_size=100&statuses=active&query={q}", 8) or {}
        h = r.get(f"{G}/v1/asset-prices/history?assets=crypto:{asset}&from={int(clock()) - 20}&to=0&bucket=ASSET_PRICE_BUCKET_1S", 8) or {}
        cs = [k for s in h.get("series", []) for k in s.get("candles", [])]
        ms = [x["marketSlug"] for x in j.get("programs", []) if x.get("instrumentState") == "INSTRUMENT_STATE_OPEN"
              and (x.get("timePeriods") or [{}])[0].get("programId", "").startswith("crypto_" + prog)]
        ms = [m for m in ms if m.rsplit("-", 1)[1].isdigit()]
        if cs:
            px = float(cs[-1]["close"])
            out += [(prog, m) for m in sorted(ms, key=lambda m: abs(float(m.rsplit("-", 1)[1]) - px))[:n]]
    return out


def p_crypto15(c, w):
    def f(j):
        md = j.get("marketData") or {}
        if not md:
            return None
        st = md.get("stats") or {}
        return dict(c=c, w=w, t=round(clock(), 2), tt=md["transactTime"], b=levels(md.get("bids")), o=levels(md.get("offers")),
                    ltp=(st.get("lastTradePx") or {}).get("value"), ltq=st.get("lastTradeQty"), ltt=st.get("lastTradeSetTime"),
                    vol=st.get("sharesTraded"), oi=st.get("openInterest"))
    return f


def p_daily(prog, slug):
    def f(j):
        md = j.get("marketData") or {}
        return md and dict(p=prog, m=slug, t=round(clock(), 2), tt=md["transactTime"], b=near(md.get("bids"), 1), o=near(md.get("offers"), -1))
    return f


def p_window(c, w):
    def f(j):
        mk = ((j.get("event") or {}).get("markets") or [None])[0]
        if not mk:
            return None
        a = mk.get("assetPriceTerms") or {}
        return dict(c=c, w=w, status=mk.get("status"), strike=(a.get("priceToBeat") or {}).get("value"),
                    settle=(a.get("settlementPrice") or {}).get("value"), prices=mk.get("outcomePrices"), fee=mk.get("feeCoefficient"))
    return f


def p_outcome(prog, slug):
    def f(j):
        ms = (j.get("event") or {}).get("markets") or []
        return ms and dict(p=prog, m=slug, status=ms[0].get("status"), prices=ms[0].get("outcomePrices"))
    return f


def p_coinbase(c, w):
    def f(j):
        return j and dict(c=c, w=w, t=round(clock(), 2), tr=[[x["time"], x["side"], x["size"], x["price"]] for x in j])
    return f


class Loop:
    def __init__(self, r):
        self.r, self.daily, self.daily_at, self.di, self.pending, self.cb_done = r, [], 0.0, 0, [], None
        self.quiet, self.open = {}, {}                     # hourly: slug -> ask again at; (prog, event slug) -> expiry

    def cycle(self):
        """One 30 s cycle (the caller sleeps out the rest of it)."""
        r, t0 = self.r, clock()
        w = int(t0 // 900) * 900
        nxt = w + 900
        soon = nxt - t0 < 45                               # the last cycle before an open keeps clear of the open
        if w not in self.pending:
            self.pending.append(w)                         # its events are read four minutes after it closes
        for c in COINS:                                    # eight books, one per coin, once per 30 s copy
            r.record("crypto15", f"{G}/v1/markets/{mslug(c, w)}/book", p_crypto15(c, w))
        due = [p for p in self.pending if clock() >= p + 900 + 240]
        if not soon and not r.down(G):
            for prog, (pre, a, span) in HOURLY.items():
                secs = 3600 if span == "1h" else 900
                x = int(clock() // secs) * secs
                ev = datetime.fromtimestamp(x, timezone.utc).strftime(f"{a}-updown-{span}-%Y-%m-%d-%H%Mz")
                if clock() < self.quiet.get(prog, 0):
                    continue
                if r.record("hourly", f"{G}/v1/markets/{pre}-{ev}/book", p_daily(prog, f"{pre}-{ev}")):
                    self.open[(prog, pre, ev)] = x + secs
                else:
                    self.quiet[prog] = min(clock() + 300, x + secs)
            for k in [k for k, x in self.open.items() if clock() >= x + 300]:
                x = self.open.pop(k)
                if clock() < x + 7200:
                    r.record("hourly_outcomes", f"{G}/v1/events/slug/{k[2]}", p_outcome(k[0], f"{k[1]}-{k[2]}"), 8)
            if clock() - self.daily_at > 600:
                self.daily_at = clock()
                try:
                    self.daily = ladder(r) or self.daily
                except Exception as e:
                    r.bump("malformed", "ladder")
                    r.s["last_malformed"] = f"{r.iso(clock())} ladder {type(e).__name__}: {str(e)[:80]}"
            for _ in range(0 if due else min(DAILY_PER_CYCLE, len(self.daily))):
                prog, slug = self.daily[self.di % len(self.daily)]
                self.di += 1
                r.record("daily", f"{G}/v1/markets/{slug}/book", p_daily(prog, slug))
            for w0 in due:
                self.pending.remove(w0)
                for c in COINS:
                    r.record("windows", f"{G}/v1/events/slug/{eslug(c, w0)}", p_window(c, w0), 8)
        self.pending = self.pending[-8:]                   # after a long stand-down only the last two hours are asked for
        if nxt - clock() < 32 and self.cb_done != nxt and clock() < nxt + 1:
            self.cb_done = nxt
            nap(max(0, nxt - 1.0 - clock()))               # Coinbase trades at open - 1 s; skipped if already late
            for c, p in CBP.items():
                r.record("coinbase", f"{CB}/products/{p}/trades?limit=1000", p_coinbase(c, nxt), 5)
        r.s["daily_markets"], r.s["alive"] = len(self.daily), r.iso(clock())
        r.save()
        return t0


def main():
    r = Rec(os.environ["MANDEL_REC_STATE"])

    def stop(*_):
        r.save()
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, stop)
    loop = Loop(r)
    while True:
        t0 = loop.cycle()
        nap(max(0, t0 + 30 - clock()))


if __name__ == "__main__":
    main()
