"""Fake venue and fake clock; no network."""
import json

import httpx
import pytest

from experimental.sportsdaytrader.rec_ttpre import __main__ as R

T0 = 1_800_000_000


class Resp:
    def __init__(self, body=None, code=200, age=0):
        self.body, self.status_code, self.headers = body, code, {"age": str(age)}

    def json(self):
        if self.body is None:
            raise ValueError("no json")
        return self.body


class Venue:
    """Matches: slug -> start, real live time, end time, price functions."""

    def __init__(self, clock):
        self.clock, self.m, self.fail, self.calls, self.flag_lag, self.age = clock, {}, {}, [], 0, 0

    def add(self, slug, start, live=None, end=None, pre=0.70, play=0.40, won=False):
        self.m[slug] = dict(start=start, live=live or start, end=end or start + 1500, pre=pre, play=play, won=won)

    def get(self, url, params=None):
        path = url.replace(R.GATEWAY, "")
        self.clock.t += 0.1
        self.calls.append((self.clock.t, path))
        for key, resp in self.fail.items():
            if key in path:
                r = resp() if callable(resp) else resp
                if r is not None:
                    return r
        if path == "/v1/sports":
            return Resp({"sports": [{"sport": "setkameua", "series": "149"}, {"sport": "wtt", "series": "212"}, {"sport": "nba", "series": "4"}]})
        if path == "/v1/events":
            a, b = R._ts(params["startTimeMin"]), R._ts(params["startTimeMax"])
            evs = [self.event(s, m) for s, m in sorted(self.m.items()) if a <= m["start"] <= b] if params["seriesId"] == "149" else []
            return Resp({"events": evs[: params["limit"]]}, age=self.age)
        slug, kind = path.split("/")[3:5]
        m, t = self.m[slug], self.clock.t
        p = m["pre"](t) if callable(m["pre"]) else m["pre"]
        p = p if t < m["live"] else m["play"]
        v = lambda x: {"value": f"{x:.4f}"}
        if kind == "bbo":
            return Resp({"marketData": {"bestBid": v(p - 0.01), "bestAsk": v(p + 0.01)}})
        return Resp({"marketData": {"bids": [{"px": v(p - 0.02), "qty": "9"}, {"px": v(p - 0.01), "qty": "25"}],
                                    "offers": [{"px": v(p + 0.01), "qty": "7"}], "transactTime": "x"}})

    def event(self, s, m):
        t = self.clock.t - self.age
        live, ended = m["live"] + self.flag_lag <= t < m["end"], t >= m["end"]
        px = ("1", "0") if m["won"] else ("0", "1")
        return {"id": "e" + s, "startTime": R._iso(m["start"]),
                "eventState": {"live": live, "ended": ended, "score": ("11-5, 11-5, 11-5" if m["won"] else "5-11, 5-11, 5-11") if ended else "1-0" if live else ""},
                "markets": [{"slug": s, "sportsMarketTypeV2": R.ML, "closed": ended, "status": "MARKET_STATUS_RESOLVED" if ended else "MARKET_STATUS_ACTIVE",
                             "outcomePrices": '["0.31","0.33"]', "marketSides": [{"long": False, "price": px[1]}, {"long": True, "price": px[0]}]}]}


class Clock:
    t = float(T0)


@pytest.fixture
def env(tmp_path, monkeypatch):
    c = Clock()
    monkeypatch.setattr(R, "now", lambda: c.t)
    monkeypatch.setattr(R, "sleep", lambda s: setattr(c, "t", c.t + s))
    return c, Venue(c), tmp_path


def until(rec, c, t):
    while c.t < t:
        rec.step()


def matches(p):
    return [json.loads(x) for x in (p / "matches.jsonl").open()] if (p / "matches.jsonl").exists() else []


@pytest.mark.parametrize("phase", range(0, 300, 20))
@pytest.mark.parametrize("cache", (0, 30))
def test_in_play_quote_never_becomes_L(env, phase, cache):
    c, v, p = env
    v.age = cache
    start = T0 + 4 * 3600
    v.add("m", start, live=start + phase)                     # flat 0.70 before, 0.40 the moment play starts
    until(R.Recorder(p, v), c, start + 3600)
    (row,) = matches(p)
    assert row["first_seen"] == "live" and row["l"]["t"] < start + phase and abs(row["l"]["bid"] - 0.69) < 1e-9
    tr, why = R.trade(row)
    assert why == "ok" and tr["cell"] == "flat"


def test_real_drift_is_kept_and_sized(env):
    c, v, p = env
    start = T0 + 4 * 3600
    v.add("m", start, pre=lambda t: 0.70 if t < start - 7200 else 0.56, won=False)
    until(R.Recorder(p, v), c, start + 3600)
    (row,) = matches(p)
    tr, _ = R.trade(row)
    assert tr["cell"] == "against" and tr["d"] == -0.14 and tr["ask"] == 0.45 and tr["size"] == 25
    assert row["o_lead"] >= 3 * 3600 and row["rules"] == R.RULES
    s = json.loads((p / "summary.json").read_text())
    assert s["cells"]["against_12"]["n"] == 1 and s["status"] == "ok"


def test_full_page_is_split(env):
    c, v, p = env
    for i in range(250):
        v.add(f"m{i:03d}", T0 + 3600 + i * 200)
    rec = R.Recorder(p, v)
    rec.listing()
    assert len(rec.S["book"]) == 250


def test_crash_after_append_gives_one_row(env):
    c, v, p = env
    start = T0 + 4 * 3600
    v.add("m", start)
    rec = R.Recorder(p, v)
    until(rec, c, start + 600)
    before = (p / "state.json").read_text()
    until(rec, c, start + 3600)
    assert len(matches(p)) == 1
    (p / "state.json").write_text(before)                     # the crash: row appended, state not saved
    with (p / "matches.jsonl").open("a") as f:
        f.write('{"slug": "cut sho')
    rec = R.Recorder(p, v)
    until(rec, c, c.t + 3600)
    assert len(rec.rows("matches.jsonl")) == 1 and rec.S["gaps"][-1]["why"] == "restart"
    assert json.loads((p / "summary.json").read_text())["matches_finished"] == 1


def test_404_drops_only_that_market(env):
    c, v, p = env
    start = T0 + 4 * 3600
    v.add("good", start)
    v.add("gone", start)
    v.fail["/gone/"] = Resp({}, 404)
    rec = R.Recorder(p, v)
    until(rec, c, start + 3600)
    assert [r["slug"] for r in matches(p)] == ["good"] and rec.S["gaps"] == []
    assert rec.rows("unresolved.jsonl")[0]["why"] == "404" and rec.S["skips"]["404"] >= 4


def test_bad_json_and_malformed_rows_do_not_kill(env):
    c, v, p = env
    start = T0 + 4 * 3600
    v.add("good", start)
    v.add("bad", start)
    v.fail["/bad/"] = Resp(None)
    real = v.event
    v.event = lambda s, m: {"id": "x", "markets": "nonsense"} if s == "bad" and c.t > T0 + 60 else real(s, m)
    rec = R.Recorder(p, v)
    until(rec, c, start + 3600)
    assert [r["slug"] for r in matches(p)] == ["good"] and rec.S["skips"]["not json"] >= 1 and rec.S["skips"]["malformed event"] >= 1


def test_many_failures_escalate(env):
    c, v, p = env
    for i in range(6):
        v.add(f"m{i}", T0 + 4 * 3600)
    v.fail["/bbo"] = Resp({}, 503)
    rec = R.Recorder(p, v)
    rec.step()
    assert rec.S["pause"]["kind"] == "backoff" and sum("/bbo" in x[1] for x in v.calls) == 3


def test_429_then_recovery(env):
    c, v, p = env
    start = T0 + 4 * 3600
    v.add("m", start)
    v.fail["/v1/"] = lambda: Resp({}, 429) if T0 + 600 < c.t < T0 + 900 else None
    rec = R.Recorder(p, v)
    until(rec, c, start + 3600)
    n = sum(T0 + 600 < t < T0 + 900 for t, _ in v.calls)
    assert n <= 4 and len(matches(p)) == 1 and rec.S["pause"] is None
    assert rec.S["gaps"] and all(g["why"].startswith("backoff") for g in rec.S["gaps"])
    assert R.union_seconds(rec.S["gaps"]) >= 180


def test_403_pauses_a_day_and_says_so(env):
    c, v, p = env
    v.add("m", T0 + 4 * 3600)
    v.fail["/v1/"] = Resp({}, 403)
    rec = R.Recorder(p, v)
    until(rec, c, T0 + 7200)
    s = json.loads((p / "summary.json").read_text())
    assert len(v.calls) == 1 and s["status"] == "refused" and s["gap_seconds"] >= 6000
    rec = R.Recorder(p, v)                                    # a restart does not end the pause
    until(rec, c, T0 + 80000)
    assert len(v.calls) == 1


def test_timeout_is_charged_to_the_item(env):
    c, v, p = env
    v.add("m", T0 + 4 * 3600)

    def boom():
        raise httpx.ReadTimeout("slow")
    v.fail["/bbo"] = boom
    rec = R.Recorder(p, v)
    rec.step()
    assert rec.S["skips"] == {"ReadTimeout": 1} and rec.S["pause"] is None


def test_settlement():
    m = {"status": "MARKET_STATUS_RESOLVED", "marketSides": [{"long": False, "price": "0"}, {"long": True, "price": "1"}]}
    assert R.resolved(m) == 1.0 and R.resolved({**m, "status": "MARKET_STATUS_ACTIVE"}) is None
    base = {"rules": R.RULES, "first_seen": "live", "live_t": 1, "lg": "x"}
    assert R.trade({**base, "long_won": None})[1] == "void"
    assert R.trade({**base, "long_won": True, "rules": 1})[1] == "old rules version"
    assert R.trade({**base, "long_won": True, "first_seen": "ended"})[1] == "never seen live"
    assert R.trade({**base, "long_won": True, "score_ok": False})[1] == "score disagrees with settlement"


def test_cut_edges_are_exact():
    q = lambda t, m: {"t": t, "bid": m - 0.01, "ask": m + 0.01, "bid_sz": 5, "ask_sz": 5}
    row = {"rules": R.RULES, "first_seen": "live", "live_t": 300, "lg": "x", "long_won": False, "o": q(0, 0.70), "l": q(100, 0.58)}
    tr, _ = R.trade(row)
    assert tr["d"] == -0.12 and R.cells([tr])["against_12"]["n"] == 1
