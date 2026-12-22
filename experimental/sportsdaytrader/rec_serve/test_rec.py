"""Fake sources and fake clock; no network."""
import gzip
import json

import httpx
import pytest

from experimental.sportsdaytrader.rec_serve import __main__ as R

T0 = 1_800_000_000


class Clock:
    def __init__(self):
        self.t = float(T0)

    def sleep(self, s):
        assert s >= 0
        self.t += s


class Resp:
    def __init__(self, body=None, code=200, age=None):
        self.body, self.status_code, self.headers = body, code, {} if age is None else {"age": str(age)}

    def json(self):
        if self.body is None:
            raise ValueError("no json")
        return self.body


class Fake:
    """One game is finished every 240 s. Kalshi shows it `trail` seconds after the venue."""

    def __init__(self, clock, trail=0, start=600, n=1):
        self.c, self.trail, self.start, self.n = clock, trail, T0 + start, n
        self.calls, self.fail, self.stop, self.ended, self.book_t, self.over = [], {}, None, False, {}, None

    def games(self, late=0):
        return min(12, max(0, int((self.c.t - late - self.start) // 240)))

    def get(self, url, params=None):
        self.c.t += 0.1
        path = url.replace(R.KALSHI, "K").replace(R.VENUE, "V")
        self.calls.append((self.c.t, path, params))
        for key, f in self.fail.items():
            if key in path and (r := f()) is not None:
                return r
        if path == "K/milestones":
            if params["competition"] != "ATP":
                return Resp({"milestones": []})
            return Resp({"milestones": [{"id": f"m{i}", "title": "A vs B", "start_date": R._iso(self.start), "source_id": f"sr:sport_event:{i}",
                                         "details": {"status": "scheduled", "first_competitor_id": "a", "second_competitor_id": "b"}} for i in range(self.n)]})
        if path == "K/live_data/batch":
            g = self.games(self.trail)
            a, b = min(g, 6), max(0, g - 6)
            d = {"competitor1_round_scores": [{"score": a}], "competitor2_round_scores": [{"score": b}], "stoppage_status": self.stop,
                 "competitor1_statistics": {"aces": g}, "widget_status": "finished" if self.over and self.c.t > self.over else "live"}
            return Resp({"live_datas": [{"milestone_id": v, "details": d} for _, v in params]})
        if path == "V/v1/events":
            g, live = self.games(), self.c.t >= self.start and not self.ended
            return Resp({"events": [{"title": "A vs. B", "startTime": R._iso(self.start), "markets": [{"slug": f"aec-atp-a{i}-b{i}", "sportsMarketTypeV2": R.ML}],
                                     "eventState": {"sportradarGameId": f"sr:sport_event:{i}", "live": live, "score": f"{min(g, 6)}-{max(0, g - 6)}:0-0"}} for i in range(self.n)]
                                    + [{"markets": [{"slug": "aec-itfme-x-y", "sportsMarketTypeV2": R.ML}], "eventState": {"live": True}}]} if params["offset"] == 0 else {"events": []})
        t0 = self.book_t.setdefault(path, self.c.t)                 # a 30 s cache
        if self.c.t - t0 > 30:
            t0 = self.book_t[path] = self.c.t
        return Resp({"marketData": {"bids": [{"px": {"value": "0.40"}, "qty": "5"}, {"px": {"value": "0.41"}, "qty": "7"}], "offers": [{"px": {"value": "0.43"}, "qty": "3"}]}},
                    age=int(self.c.t - t0))


@pytest.fixture
def env(tmp_path, monkeypatch):
    c = Clock()
    monkeypatch.setattr(R, "now", lambda: c.t)
    monkeypatch.setattr(R, "sleep", c.sleep)

    def make(**kw):
        f = Fake(c, **kw)
        return R.Recorder(tmp_path, f), f
    return c, make, tmp_path


def run(rec, c, secs):
    end = c.t + secs
    while c.t < end:
        rec.step()


def rows(root, kind=None):
    out = []
    for p in sorted(root.glob("rows-*")):
        out += [json.loads(x) for x in (gzip.open(p, "rt") if p.suffix == ".gz" else p.open())]
    return [r for r in out if kind in (None, r["k"])]


def gaps_between(f, prefix):
    t = [x[0] for x in f.calls if x[1].startswith(prefix)]
    return [b - a for a, b in zip(t, t[1:])]


def summary(rec, root):
    rec.summary()
    return json.loads((root / "summary.json").read_text())


def test_records_joins_and_measures_the_lag(env):
    c, make, root = env
    rec, f = make(trail=40)
    run(rec, c, 3000)
    s = summary(rec, root)
    assert s["matches"]["in_both"] == 1 and s["with_statistics"] == 1
    lag = s["kalshi_seconds_after_venue"]
    assert lag["games"] >= 7 and 25 <= lag["median"] <= 55
    k = rows(root, "k")
    assert len(k) == len({json.dumps(r["d"]) for r in k}) and k[-1]["sr"] == "sr:sport_event:0"      # only changes are stored
    assert {r["slug"] for r in rows(root, "b")} == {"aec-atp-a0-b0"}                                  # ITF is left out
    b = rows(root, "b")[0]
    assert (b["bid"], b["bsz"], b["ask"]) == (0.41, 7.0, 0.43)


def test_lag_sign_when_kalshi_is_first(env):
    c, make, root = env
    rec, f = make(trail=-60)
    run(rec, c, 3000)
    assert summary(rec, root)["kalshi_seconds_after_venue"]["median"] < -40


def test_request_rates(env):
    c, make, root = env
    rec, f = make(n=30)
    run(rec, c, 2400)
    assert min(gaps_between(f, "K")) >= 5 and min(gaps_between(f, "V")) >= 0.5 - 1e-9
    lists = [x[0] for x in f.calls if x[1] == "K/milestones"]
    assert min(b - a for a, b in zip(lists, lists[1:])) >= R.LIST_GAP - 1 and len(lists) <= 8
    assert len([x for x in f.calls if x[1] == "K/live_data/batch"]) <= 2400 / 15 + 2
    per = {}
    for t, p, _ in f.calls:
        if p.endswith("/book"):
            per.setdefault(p, []).append(t)
    assert len(per) == 30 and all(b - a >= 1 for v in per.values() for a, b in zip(v, v[1:])) and max(map(len, per.values())) <= 1800 / 30 + 3


def test_books_are_current_copies(env):
    c, make, root = env
    rec, f = make()
    f.book_t["V/v1/markets/aec-atp-a0-b0/book"] = T0 + 585.0        # someone else filled the cache first
    run(rec, c, 1800)
    ages = [r["t"] - r["asof"] for r in rows(root, "b")][1:]
    assert ages and sum(a <= 2 for a in ages) / len(ages) > 0.9


def test_quiet_when_nothing_is_due(env):
    c, make, root = env
    rec, f = make(start=20 * 3600)
    run(rec, c, 3600)
    assert not [x for x in f.calls if x[1] == "K/live_data/batch"] and len([x for x in f.calls if x[1] == "V/v1/events"]) <= 8


def test_batches_of_fifty(env):
    c, make, root = env
    rec, f = make(n=70)
    run(rec, c, 1500)
    b = [x[2] for x in f.calls if x[1] == "K/live_data/batch"]
    assert max(map(len, b)) == 50 and {v for q in b[:2] for _, v in q} == {f"m{i}" for i in range(70)}
    assert len(rec.S["v"]) == R.MAX_MATCHES


@pytest.mark.parametrize("code,least,most", [(429, 600, 700), (403, 86400, 86500), (401, 86400, 86500)])
def test_refusal_stops_only_that_source(env, code, least, most):
    c, make, root = env
    rec, f = make()
    run(rec, c, 900)
    t0, hit = c.t, []
    f.fail["K/"] = lambda: None if hit else (hit.append(c.t), Resp(code=code))[1]
    run(rec, c, 500)
    assert len(hit) == 1 and not [x for x in f.calls if x[1].startswith("K") and x[0] > hit[0]]
    assert [x for x in f.calls if x[1].startswith("V") and x[0] > hit[0] + 100]
    assert "stopped" in summary(rec, root)["status"]["kalshi"] and summary(rec, root)["status"]["venue"] == "ok"
    f.start += 10 ** 6
    run(rec, c, most)
    g = [g for g in rec.S["gaps"] if g["src"] == "kalshi"]
    assert len(g) == 1 and least <= g[0]["to"] - g[0]["from"] <= most


def test_429_doubles_and_survives_a_restart(env):
    c, make, root = env
    rec, f = make()
    f.fail["K/"] = lambda: Resp(code=429)
    run(rec, c, 700)
    n = len([x for x in f.calls if x[1].startswith("K")])
    assert n == 2
    rec2 = R.Recorder(root, f)
    run(rec2, c, 1000)
    assert len([x for x in f.calls if x[1].startswith("K")]) == 2
    assert any(g["why"] == "restart" for g in rec2.S["gaps"]) and len(rec2.S["starts"]) == 2


def test_three_failures_stop_then_recover(env):
    c, make, root = env
    rec, f = make()
    run(rec, c, 900)
    end = c.t + 60

    def boom():
        if c.t < end:
            raise httpx.ConnectTimeout("x")
    f.fail["K/"] = boom
    run(rec, c, 600)
    assert any(g["src"] == "kalshi" and "three failures" in g["why"] for g in rec.S["gaps"]) and rec.kalshi.up()
    assert rows(root, "k")[-1]["t"] > end


def test_bad_answers_do_not_crash(env):
    c, make, root = env
    rec, f = make()
    run(rec, c, 700)
    odd = iter([Resp(None), Resp([1]), Resp({"live_datas": [{"x": 1}, {"milestone_id": "zz", "details": {}}, {"milestone_id": "m0", "details": {"competitor1_round_scores": "q"}}]})] + [None] * 999)
    f.fail["K/live"] = lambda: next(odd)
    ev = iter([Resp({"events": [{"markets": [{}]}, {"markets": [{"sportsMarketTypeV2": R.ML}]}, {}]})] + [None] * 999)
    f.fail["V/v1/events"] = lambda: next(ev)
    run(rec, c, 300)
    assert rec.S["rows"]["malformed live data"] >= 2 and rec.S["rows"]["malformed event"] >= 1


def test_stoppage_is_listed_once_and_match_end_stops_polling(env):
    c, make, root = env
    rec, f = make()
    run(rec, c, 900)
    f.stop = "medical_timeout"
    run(rec, c, 600)                                                # the score moves on, the stoppage stays
    f.stop = None
    f.over = c.t + 60
    f.ended = False
    run(rec, c, 200)
    assert [x["status"] for x in summary(rec, root)["stoppages"]] == ["medical_timeout"]
    n = len([x for x in f.calls if x[1] == "K/live_data/batch"])
    f.ended = True
    run(rec, c, 600)
    assert len([x for x in f.calls if x[1] == "K/live_data/batch"]) == n and not rec.S["v"]


def test_a_missed_game_gives_no_lag(env):
    c, make, root = env
    rec, _ = make()
    rec.seen("s", "v", 3, 100)
    rec.seen("s", "v", 4, 200)
    rec.seen("s", "k", 2, 100)
    rec.seen("s", "k", 4, 230)
    assert rec.S["lag"] == []
    rec.seen("s", "v", 5, 300)
    rec.seen("s", "k", 5, 312)
    rec.seen("s", "k", 4, 320)
    rec.seen("s", "k", 5, 330)
    assert rec.S["lag"] == [12]


def test_game_counts():
    assert R.games_venue("7-6(7-5), 4-6, 1-0:15-0") == 24 and R.games_venue("3-5, 6-1, 10-5") is None and R.games_venue(None) is None
    k = {"competitor1_round_scores": [{"score": 6, "tiebreak_score": 7}, {"score": 1}], "competitor2_round_scores": [{"score": 7}, {"score": 0}]}
    assert R.games_kalshi(k) == 14 and R.games_kalshi({}) is None


def test_days_rotate_and_raw_rows_stop_at_the_limit(env, monkeypatch):
    c, make, root = env
    rec, f = make(start=600)
    run(rec, c, 1200)
    c.t += 86400
    rec.row("b", {"t": c.t})
    assert list(root.glob("rows-*.gz")) and len(list(root.glob("rows-*.jsonl"))) == 1
    n = len(rows(root))
    monkeypatch.setattr(R, "RAW_MAX", 10)
    rec.summary()
    rec.row("b", {"t": c.t})
    assert len(rows(root)) == n and summary(rec, root)["raw_stopped"]
    assert (root / "summary.json").stat().st_size < 200_000


def test_no_secrets_and_only_two_hosts():
    src = open(R.__file__).read()
    assert src.count("os.environ") == 1 and "MANDEL_REC_STATE" in src and ".post(" not in src
    assert set(__import__("re").findall(r"https://[^/\"]+", src)) == {"https://api.elections.kalshi.com", "https://gateway.polymarket.us"}
