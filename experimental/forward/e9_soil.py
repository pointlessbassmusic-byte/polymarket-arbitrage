"""E9 forward soil screen (GUIDE.md section 5; frozen model ideas/soil_frozen.json, fitted 2026-12-15).
Scores each theory Mandel preregisters from 2026-12-16 with the frozen coefficients, once, when first seen.
Append-only: experimental/forward/E9_soil.jsonl. Reads Mandel's branch read-only (git show origin/claude/mandel-genesis).
`score` appends new scores; `read` reports the claim (bottom third flowers at under half the rate of the rest) once
60 scored theories are decided."""
import datetime as dt, json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "E9_soil.jsonl"); FROZEN = json.load(open(os.path.join(ROOT, "experimental/ideas/soil_frozen.json")))
REF = "origin/claude/mandel-genesis"


def show(path):
    return subprocess.run(["git", "-C", ROOT, "show", f"{REF}:{path}"], capture_output=True, text=True, check=True).stdout


def features(t):
    toks = {x.strip().lower() for x in re.split(r"[,;]", str(t.get("trial", {}).get("data", "") or "")) if x.strip()}
    op = {o.split(":")[0] for o in t.get("origin", [])}
    f = {"intercept": 1.0, f"kind={t.get('kind')}": 1.0}
    f.update({f"origin={p}": 1.0 for p in op})
    f.update({"has_parent": float(bool(t.get("parent"))), "has_web_sweep": float(bool(t.get("web_sweep"))), "has_supersedes": float(bool(t.get("supersedes")))})
    try:
        f["log10_min_n"] = math.log10(max(float(t.get("trial", {}).get("min_n")), 1.0))
    except (TypeError, ValueError):
        f["min_n_missing"] = 1.0
    f.update({f"data={x}": 1.0 for x in toks})
    return f


VERDICT = os.path.join(HERE, "E9_VERDICT.json")     # read once on 2026-12-29 at 62 decided; the record is closed


def score():
    if os.path.exists(VERDICT):
        print("E9 is closed (read 2026-12-29: FAIL); nothing scored"); return
    subprocess.run(["git", "-C", ROOT, "fetch", "-q", "origin", "claude/mandel-genesis"], check=True)
    pre = {}
    for l in show("mandel/state/ledger.jsonl").splitlines():
        d = json.loads(l)
        if d["kind"] == "theory.preregistered" and d["ts"] >= "2026-12-16":
            pre.setdefault(d["payload"].get("id") or d["payload"]["theory"], d["ts"])     # the field was renamed on 2026-12-27
    th = {t["id"]: t for t in json.loads(show("mandel/theories/registry.json"))["theories"]}
    seen = {json.loads(l)["id"] for l in open(OUT)} if os.path.exists(OUT) else set()
    c = FROZEN["coefficients"]; n = 0; miss = []
    with open(OUT, "a") as fo:
        for tid, ts in sorted(pre.items(), key=lambda z: z[1]):
            if tid in seen:
                continue
            t = th.get(tid)
            if t is None:
                miss.append(tid); continue
            z = sum(c.get(k, 0.0) * v for k, v in features(t).items())
            fo.write(json.dumps({"id": tid, "registered_ts": ts, "scored_ts": dt.datetime.now(dt.timezone.utc).isoformat(),
                                 "kind": t.get("kind"), "status_at_scoring": t.get("status"), "p_flower": 1 / (1 + math.exp(-z))}) + "\n"); n += 1
    print("scored", n, "new; total", len(seen) + n, "; not in registry yet", len(miss))


def read():
    if os.path.exists(VERDICT):
        v = json.load(open(VERDICT)); print("E9 read once on", v["read_on"], "at", v["decided"], "decided:", v["verdict"], v["rates"]); return
    rows = [json.loads(l) for l in open(OUT)]
    th = {t["id"]: t for t in json.loads(show("mandel/theories/registry.json"))["theories"]}
    fwd = [r for r in rows if r["status_at_scoring"] not in ("supported", "not_supported")]   # decided before scoring: not forward
    dec = [(r["p_flower"], th[r["id"]]["status"] == "supported") for r in fwd if th.get(r["id"], {}).get("status") in ("supported", "not_supported")]
    print("scored", len(rows), "forward", len(fwd), "decided", len(dec))
    if len(dec) < 60:
        print("not read yet: needs 60 decided"); return
    dec.sort(); k = len(dec) // 3; lo = dec[:k]; rest = dec[k:]
    rl = sum(y for _, y in lo) / len(lo); rr = sum(y for _, y in rest) / len(rest)
    print(f"bottom third flowers {rl:.3f}, rest {rr:.3f}; claim (bottom < half of rest): {'PASS' if rl < rr / 2 else 'FAIL'}")


if __name__ == "__main__":
    {"score": score, "read": read}[sys.argv[1] if len(sys.argv) > 1 else "score"]()
