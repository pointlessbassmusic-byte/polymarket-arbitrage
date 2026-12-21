"""Nightly forward-evidence update (PREREGISTRATION_FW.md). Reads Mandel's grades.json with git; writes graph_fw.json and
appends one row to forward/fw_weights.jsonl. Frozen k, se, N0; no refit."""
import datetime as dt, json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.dirname(os.path.dirname(HERE)); N0 = 30
subprocess.run(["git", "-C", ROOT, "fetch", "-q", "origin", "claude/mandel-genesis"], check=True)
sha = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "FETCH_HEAD"], capture_output=True, text=True, check=True).stdout.strip()
G = json.loads(subprocess.run(["git", "-C", ROOT, "show", "FETCH_HEAD:mandel/state/tracker/grades.json"], capture_output=True, text=True, check=True).stdout)
v22 = json.load(open(os.path.join(HERE, "graph_v22.json"))); K, SE = v22["k"], v22["se"]
src = {l["id"]: l for l in json.load(open(os.path.join(HERE, "graph_v2.json")))["links"]}
arms = {}
for a in G:
    for l in a.get("links") or []:
        arms.setdefault(l["id"], []).append(a)
out, moved = [], []
for l in v22["links"]:
    s = src[l["id"]]; A = arms.get(l["id"], []); w = l["w_v22"]; ready = l["ready_v22"]; note = "no arm"
    nobs = lambda a: a.get("n_fw_obs") or a.get("n_now") or 0          # amendment A1: the t's own n when given
    n_fw = max([a.get("n_now") or 0 for a in A], default=0); d_fw = t_fw = None
    eff = sorted([a for a in A if nobs(a) > 0 and (a.get("t_fw") is not None or a.get("d_fw") is not None)], key=lambda a: -nobs(a))
    if A:
        note = "count only"
    if eff and nobs(eff[0]) >= (s["n_fw"] or 0):
        a = eff[0]; n = nobs(a); d_fw = a["d_fw"] if a.get("d_fw") is not None else a["t_fw"] / math.sqrt(n)
        t_fw = a["t_fw"] if a.get("t_fw") is not None else d_fw * math.sqrt(n); d_is = s["d_is"]
        if d_is is None:
            base = d_fw * n / (n + N0)
        else:
            n0 = max(N0, 1 / (SE * abs(d_is)) ** 2) if d_is else N0
            base = (n0 * K * d_is + n * d_fw) / (n0 + n)
        w = base * s["f_rep"]
        if s.get("deep_reference") is False and w > 0:
            w = 0.0
        ready = bool(w > 0 and l["registered"].startswith(("supported", "PASS")) and not s["trade_fail"] and t_fw > -2
                     and l["id"] not in ("pm:kalshi-pm-maker", "pm:touch-queue"))
        note = f"effect from {a['id']}"
    if any(a.get("grade") == "F" for a in A):
        ready = False; note += "; an arm failed its registered read"
    row = {"id": l["id"], "from": l["from"], "w_v22": l["w_v22"], "w_fw": w, "ready_v22": l["ready_v22"], "ready_fw": bool(ready),
           "n_fw": n_fw, "d_fw": d_fw, "arms": [{"id": a["id"], "mode": a["mode"], "n_now": a.get("n_now"), "grade": a.get("grade"), "t_fw": a.get("t_fw"), "n_fw_obs": a.get("n_fw_obs"), "mean_bp_fw": a.get("mean_bp_fw")} for a in A], "note": note}
    out.append(row)
    if abs(w - l["w_v22"]) > 0.02 or bool(ready) != l["ready_v22"]:
        moved.append(row)
day = str(dt.datetime.now(dt.timezone.utc).date())
json.dump({"day": day, "grades_at": sha, "k": K, "links": out}, open(os.path.join(HERE, "graph_fw.json"), "w"), indent=1)
log = os.path.join(HERE, "forward", "fw_weights.jsonl")
have = {(json.loads(x)["day"], json.loads(x)["grades_at"]) for x in open(log)} if os.path.exists(log) else set()
if (day, sha) not in have:      # forward log: one row per night and source commit, never rewritten
    with open(log, "a") as f:
        f.write(json.dumps({"day": day, "grades_at": sha, "links_with_arm": sum(1 for r in out if r["arms"]), "links_with_effect": sum(1 for r in out if r["d_fw"] is not None),
                            "n_fw": {r["id"]: r["n_fw"] for r in out if r["arms"]}, "moved": [{"id": r["id"], "w_v22": r["w_v22"], "w_fw": r["w_fw"], "ready_fw": r["ready_fw"]} for r in moved]}) + "\n")
print(day, "grades at", sha, "| links with an arm", sum(1 for r in out if r["arms"]), "| with a structured effect", sum(1 for r in out if r["d_fw"] is not None), "| moved", [(r["id"], round(r["w_fw"], 4)) for r in moved])
