"""Grade every tracked paper, live and forward test, and feed the grades back to the research side.

The tracker (`mandel.live.tracker`) says what each test has counted. This module turns each row into a letter with the
rule that produced it, so progress can be read at a glance, and writes `state/tracker/feedback.json`: for every
supported result, the forward arms that descend from it and how they are doing. That file is what the discovery sweep
and the children read, so research priorities follow what live and paper records show, not only static backtests.

Grades never change a verdict and never raise size. They are data: a new row a day, nothing edited.

  A  running, counting toward its read, nothing wrong
  B  running with a recorded gap (missed sessions, a data hole, a count that is the child's own figure)
  C  running but not counting yet (zero or unknown progress)
  D  needs action: its read is due, an outage or failed phase is recorded, or it waits on a person
  F  failed its registered read, or halted
  -  proposed only (nothing running)
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

MANDEL_ROOT = Path(__file__).resolve().parents[1]
TRACKER = MANDEL_ROOT / "state" / "tracker"
ORDER = {"F": 0, "D": 1, "C": 2, "B": 3, "A": 4, "-": 5}
_GAP = re.compile(r"\bhole\b|missing|unknown|not verified|without a close decision|booked apart|left the account", re.IGNORECASE)
_WAIT = re.compile(r"waiting on the user|not started|not armed|user:|user reads|user runs", re.IGNORECASE)
_FAIL = re.compile(r"\bfailed its read\b|\bhalted\b|\bHALT\b|\bkilled\b|\bparked\b")


GUIDE_REF = "origin/claude/experimental-predictive-guide"
GUIDE_PATH = "experimental/web2/graph_v22.json"
# Guide's prediction-market links have no theory id; these are the arms each one prices.
PM_LINK_ARMS = {"pm:tennis-longshot-no": ["K-tennis-longshot-no"], "pm:touch-queue": ["K-maker-kalshi", "B-maker-pmus"],
                "pm:btc-favourite": ["H-btc-favourite"], "pm:ois-cb-buckets": ["S-fed-g10"], "pm:kalshi-cb-g10": ["S-fed-g10"],
                "pm:dk-close-pmus": ["B-book-lines"]}


def import_guide_weights(tracker_dir: Path = TRACKER, ref: str = GUIDE_REF) -> dict:
    """Snapshot Guide's link weights (its v2.2 web) from its branch into state/tracker/guide_weights.json.

    A link weight is the shrunk standardised edge against the price paid:
    w = f_rep * (n0*k*d_is + n_fw*d_fw) / (n0 + n_fw), k = 0.44 (the out-of-sample discount Guide measured),
    n0 = max(30, 1/(0.0558*|d_is|)^2), f_rep = 1 replicated / 0.5 untested / 0.25 failed; prediction-market links with
    no deeper market pricing the same event are capped at 0. Mandel copies the numbers; it does not recompute them."""
    import subprocess
    raw = subprocess.run(["git", "-C", str(MANDEL_ROOT.parent), "show", f"{ref}:{GUIDE_PATH}"], capture_output=True, text=True,
                         check=True).stdout
    g = json.loads(raw)
    commit = subprocess.run(["git", "-C", str(MANDEL_ROOT.parent), "rev-parse", "--short", ref], capture_output=True,
                            text=True, check=True).stdout.strip()
    out = {"source": f"{GUIDE_PATH} @ {commit}", "k": g.get("k"),
           "links": [{"id": x["id"], "from": x.get("from"), "w": round(x.get("w_v22") or 0.0, 4), "ready": bool(x.get("ready_v22")),
                      "depth_gated": bool(x.get("depth_gated")), "registered": x.get("registered")} for x in g["links"]]}
    (tracker_dir / "guide_weights.json").write_text(json.dumps(out, indent=1))
    return out


def arm_weights(conv: dict, tracker_dir: Path = TRACKER) -> dict:
    """arm id -> the Guide links that price it (through the arm's lineage, or the fixed map for market links)."""
    fp = tracker_dir / "guide_weights.json"
    if not fp.exists():
        return {}
    links = json.loads(fp.read_text())["links"]
    out: dict[str, list] = {}
    for c in conv["converted_rows"]:
        hits = [x for x in links if re.search(rf"\b{re.escape(c['id'])}\b", x["id"])]
        for a in c["arms"]:
            out.setdefault(a, []).extend(h for h in hits if h not in out.get(a, []))
    for x in links:
        for a in PM_LINK_ARMS.get(x["id"], []):
            out.setdefault(a, []).append(x)
    return out


def grade_row(r: dict, alerts: list) -> dict:
    """(grade, why) for one tracker row. Rules are checked worst first; the first that holds wins."""
    status = f"{r.get('status') or ''} {r.get('next_step') or ''}"
    n, target, prog = r.get("n_now"), r.get("n_target"), r.get("progress")
    mine = [a for a in alerts if a.get("node") == r["id"] or a.get("affected") == r["id"]]
    if r.get("state") == "proposed":
        return {"grade": "-", "why": "proposed only; nothing is running"}
    if r.get("read_verdict") in ("fail", "not_supported") or _FAIL.search(r.get("status") or ""):
        return {"grade": "F", "why": "failed its registered read or is halted"}
    due = [a for a in mine if a.get("kind") == "checkpoint" or a.get("severity") == "action"]
    if due:
        return {"grade": "D", "why": f"action due: {due[0].get('message', '')[:140]}"}
    if (r.get("phase_failed") or 0) > 0:
        return {"grade": "D", "why": f"{r['phase_failed']} order phase(s) failed"}
    if r.get("state") == "waiting" or (_WAIT.search(status) and not n):
        return {"grade": "D", "why": "waits on a person before it can count"}
    if prog is not None and prog >= 1:
        return {"grade": "D", "why": "reached its count: the registered read is due"}
    if not n:
        return {"grade": "C", "why": "running but nothing counted yet" if n == 0 else "running; the count is not known here"}
    gaps = []
    if (r.get("sessions_undecided") or 0) > 0:
        gaps.append(f"{r['sessions_undecided']} session(s) without a decision")
    if (r.get("outage_trips") or 0) > 0:
        gaps.append(f"{r['outage_trips']} outage trip(s) booked apart")
    if (r.get("phase_missed") or 0) > 0:
        gaps.append(f"{r['phase_missed']} phase(s) missed")
    if "child's own figures" in (r.get("verified") or ""):
        gaps.append("count is the child's own figure")
    if not gaps and _GAP.search(r.get("status") or ""):
        gaps.append("a gap is recorded in its status")
    if gaps:
        return {"grade": "B", "why": "; ".join(gaps)}
    return {"grade": "A", "why": f"counting: {n} of {target}" if target else f"counting: {n}"}


def grade_all(rows: list, alerts: list) -> list:
    out = []
    for r in rows:
        g = grade_row(r, alerts)
        out.append({"id": r["id"], "owner": r.get("owner"), "mode": r.get("mode"), "strategy": r.get("strategy"),
                    "venue": r.get("venue"), "n_now": r.get("n_now"), "n_target": r.get("n_target"),
                    "progress": r.get("progress"), "pnl_usd": r.get("pnl_usd"), "state": r.get("state"),
                    "status": r.get("status"), "next_step": r.get("next_step"), "decision": r.get("decision"),
                    "as_of": r.get("as_of"), **g})
    return sorted(out, key=lambda x: (ORDER[x["grade"]], x["owner"] or "", x["id"]))


def feedback(graded: list, conv: dict) -> dict:
    """What the forward records say back to research: per supported result, its arms and their grades; the arms that
    need attention; the supported results with no arm yet."""
    by = {g["id"]: g for g in graded}
    lineage = [{"theory": c["id"], "slug": c["slug"],
                "arms": [{"id": a, "grade": by[a]["grade"], "progress": by[a]["progress"], "mode": by[a]["mode"]}
                         for a in c["arms"] if a in by]} for c in conv["converted_rows"]]
    for row in lineage:
        gs = [a["grade"] for a in row["arms"] if a["grade"] != "-"]
        row["weakest"] = min(gs, key=lambda g: ORDER[g]) if gs else None
    counts: dict[str, int] = {}
    for g in graded:
        counts[g["grade"]] = counts.get(g["grade"], 0) + 1
    return {"grades": counts, "supported": conv["supported"], "converted": conv["converted"],
            "reaching_live": conv["live"], "lineage": lineage,
            "attention": [{"id": g["id"], "owner": g["owner"], "grade": g["grade"], "why": g["why"]}
                          for g in graded if g["grade"] in ("D", "F")],
            "backlog_underlying": [b["id"] for b in conv["backlog"] if b["kind"] == "underlying-strategy"],
            "backlog_options": len([b for b in conv["backlog"] if b["kind"] != "underlying-strategy"]),
            "findings": len(conv.get("findings", [])), "tradeable": conv.get("tradeable")}


def forward_stat(journal: list[dict]) -> dict | None:
    """Interim forward effect of a share sleeve, for link weights only (never a verdict; the registered reads stand).

    One observation per exit day: the mean return of that day's closed round trips the rules asked for (outage trips
    excluded, as in the tracker). t_fw is the per-observation t of that mean; Guide takes d_fw = t_fw / sqrt(n)."""
    from mandel.live import tracker as T
    by_day: dict = {}
    for t in T._fifo(journal)[0]:
        day = T.fill_day(t["sell"])
        if t["outage_reason"] or not day or not t["entry"]:
            continue
        by_day.setdefault(day, []).append(t["exit"] / t["entry"] - 1.0)
    x = [sum(v) / len(v) for _, v in sorted(by_day.items())]
    if len(x) < 2:
        return None
    m = sum(x) / len(x)
    sd = (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5
    if sd == 0:
        return None
    return {"t_fw": round(m / sd * len(x) ** 0.5, 3), "n_fw_obs": len(x), "mean_bp_fw": round(m * 1e4, 2)}


FORWARD_JOURNALS = {"T-559": MANDEL_ROOT / "state" / "linode" / "paper_journal" / "journal.jsonl",
                    "T-744": MANDEL_ROOT / "state" / "linode" / "live_journal" / "journal.jsonl"}


def build(today: date, tracker_dir: Path = TRACKER, journals: dict | None = None) -> dict:
    from mandel.live import conversions as cv
    rows = json.loads((tracker_dir / "strategies.json").read_text())
    ap = tracker_dir / "alerts.json"
    alerts = json.loads(ap.read_text()) if ap.exists() else []
    graded = grade_all(rows, alerts)
    conv = cv.load()
    aw = arm_weights(conv, tracker_dir)
    for g in graded:
        ls = aw.get(g["id"]) or []
        g["links"] = [{"id": x["id"], "w": x["w"], "ready": x["ready"]} for x in ls]
        g["weight"] = round(max((x["w"] for x in ls), key=abs), 4) if ls else None
    from mandel.live import tracker as T
    for g in graded:
        jp = (FORWARD_JOURNALS if journals is None else journals).get(g["id"])
        if jp and Path(jp).exists():
            g.update(forward_stat(T.split_wide(T._journal(Path(jp)))[0]) or {})
    fb = feedback(graded, conv)
    out = {"day": today.isoformat(), "graded": graded, "feedback": fb}
    (tracker_dir / "grades.json").write_text(json.dumps(graded, indent=1))
    (tracker_dir / "feedback.json").write_text(json.dumps({"day": today.isoformat(), **fb}, indent=1))
    hist = tracker_dir / "grade_history.jsonl"
    old = [json.loads(x) for x in hist.read_text().splitlines()] if hist.exists() else []
    prev_day = max((h["day"] for h in old if h["day"] < today.isoformat()), default=None)
    prev = {h["id"]: h["grade"] for h in old if h["day"] == prev_day}
    out["changes"] = [{"id": g["id"], "from": prev[g["id"]], "to": g["grade"]} for g in graded
                      if g["id"] in prev and prev[g["id"]] != g["grade"]]
    old = [h for h in old if h["day"] != today.isoformat()] + [{"day": today.isoformat(), "id": g["id"], "grade": g["grade"]}
                                                               for g in graded]
    hist.write_text("".join(json.dumps(h) + "\n" for h in old))
    return out


def record(out: dict, ledger=None) -> bool:
    """One `live.feedback` ledger row a day (a later run the same day adds nothing)."""
    from mandel.ledger import Ledger
    led = ledger or Ledger()
    day = out["day"]
    if any((ev.payload or {}).get("day") == day for ev in led.events(kind="live.feedback")):
        return False
    fb = out["feedback"]
    led.append("live.feedback", {"day": day, "grades": fb["grades"], "supported": fb["supported"],
                                 "converted": fb["converted"], "reaching_live": fb["reaching_live"],
                                 "attention": [a["id"] for a in fb["attention"]], "changes": out["changes"]}, actor="mandel")
    return True
