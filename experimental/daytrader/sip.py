"""Alpaca market-data (SIP) client for daytrader program 3.

The proxy injects the real paper keys; this module sends dummy header values and never reads,
logs or stores a key. The rate limit is shared with other jobs on the same account, so it paces
itself well under 200 calls a minute and backs off on 429.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

from pathlib import Path

DATA = "https://data.alpaca.markets"
RATE_FILE = Path(__file__).resolve().parent / "data" / "p3" / "rate.txt"
HDR = {"APCA-API-KEY-ID": "dummy", "APCA-API-SECRET-KEY": "dummy", "User-Agent": "research-client"}


class Client:
    def __init__(self, per_min: int = 110):
        self.gap = 60.0 / per_min
        self.last = 0.0
        self.calls = 0

    def get(self, path: str, params: dict) -> dict:
        url = DATA + path + "?" + urllib.parse.urlencode(params)
        for attempt in range(200):
            try:  # the rate can be changed while running: calls per minute in data/p3/rate.txt
                self.gap = 60.0 / float((RATE_FILE).read_text().strip())
            except (OSError, ValueError):
                pass
            wait = self.gap - (time.time() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.time()
            self.calls += 1
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=60) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                if e.code == 429:  # shared limit: wait a few seconds and retry, without giving up
                    time.sleep(4)
                    continue
                if e.code >= 500:
                    time.sleep(min(60, 5 * 2 ** attempt))
                    continue
                raise
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                time.sleep(min(60, 5 * 2 ** attempt))
        raise RuntimeError(f"gave up on {path}")

    def bars(self, symbols: list, timeframe: str, start: str, end: str, adjustment: str = "raw") -> dict:
        out: dict = {}
        tok = None
        while True:
            p = {"symbols": ",".join(symbols), "timeframe": timeframe, "start": start, "end": end,
                 "feed": "sip", "adjustment": adjustment, "limit": 10000}
            if tok:
                p["page_token"] = tok
            d = self.get("/v2/stocks/bars", p)
            for s, bs in (d.get("bars") or {}).items():
                out.setdefault(s, []).extend(bs)
            tok = d.get("next_page_token")
            if not tok:
                return out

    def quote_after(self, symbol: str, start: str, end: str) -> dict | None:
        d = self.get(f"/v2/stocks/{urllib.parse.quote(symbol)}/quotes",
                     {"start": start, "end": end, "feed": "sip", "limit": 50})
        for q in d.get("quotes") or []:
            if q.get("bp", 0) > 0 and q.get("ap", 0) > q.get("bp", 0):
                return q
        return None

    def corporate_actions(self, types: str, start: str, end: str) -> list:
        out, tok = [], None
        while True:
            p = {"types": types, "start": start, "end": end, "limit": 1000}
            if tok:
                p["page_token"] = tok
            d = self.get("/v1/corporate-actions", p)
            for k, v in (d.get("corporate_actions") or {}).items():
                for x in v:
                    x["_type"] = k
                    out.append(x)
            tok = d.get("next_page_token")
            if not tok:
                return out
