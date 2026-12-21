"""The control center page: grades, controls, children, weights and the feedback that goes back into research.

Reads only what the nightly refresh already writes (state/tracker/*.json, the conversion ledger, the remote halt
switch) and renders one static page, mandel/viz/control.html. The page holds no keys, no cash or equity figures and no
box paths beyond the state folders the runners already document. Its controls are copy-paste commands for the user's
own box; the page itself can change nothing.

    python3 -m mandel.live.control_center [--offline]
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TRACKER = REPO / "mandel" / "state" / "tracker"
OUT = REPO / "mandel" / "viz" / "control.html"
TEMPLATE = REPO / "mandel" / "viz" / "control_template.html"
RAW = "https://raw.githubusercontent.com/pointlessbassmusic-byte/polymarket-arbitrage"

ROLES = {
    "Mandel": "Calendar sleeve on Alpaca, research registry, final calls",
    "Guide": "Predictive web and link weights",
    "daytrader": "Intraday stocks and crypto, new-strategy search",
    "sportsdaytrader": "Same-day sports on Polymarket, new-strategy search",
    "predictionspecialist": "15 minute to 1 hour markets on Kalshi and Polymarket",
    "optionsdesk": "Options on stocks and ETFs",
    "combospecialist": "Combos on prediction, sports and 15 minute markets",
    "Kelly": "Sports plumbing, Polymarket US pilot",
    "Brier": "Sports engine, daily records",
    "Shannon": "Fed and G10 recorders",
    "Hurst": "Crypto desk, Kalshi perps",
}


def _load(name, default):
    p = TRACKER / name
    return json.loads(p.read_text()) if p.exists() else default


def _pin() -> str:
    r = subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], cwd=REPO, capture_output=True, text=True, check=False)
    return r.stdout.strip() or "<commit>"


def children(graded: list[dict]) -> list[dict]:
    out = []
    for name, role in ROLES.items():
        rows = [r for r in graded if r["owner"].split(" ")[0] == name or f"from {name}" in r["owner"]]
        g = {}
        for r in rows:
            g[r["grade"]] = g.get(r["grade"], 0) + 1
        out.append({"name": name, "role": role, "arms": len(rows), "grades": g,
                    "live": sum(r["mode"] == "live" for r in rows),
                    "attention": [r["id"] for r in rows if r["grade"] in ("F", "D")]})
    return out


def payload(offline: bool = False) -> dict:
    from mandel.live import control
    graded = _load("grades.json", [])
    fb = _load("feedback.json", {})
    try:
        switch = dict(control.EMPTY) if offline else control.read()
    except Exception:  # noqa: BLE001 (the page still renders when the remote cannot be read)
        switch = dict(control.EMPTY)
    return {"day": fb.get("day"), "pin": _pin(), "raw": RAW, "arms": graded, "feedback": fb,
            "children": children(graded), "weights": _load("guide_weights.json", {"links": []}),
            "learnings": _load("guide_learnings.json", {"learnings": [], "rejected": []}), "switch": switch}


def render(data: dict) -> str:
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    return TEMPLATE.read_text().replace("/*__DATA__*/null", blob)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    OUT.write_text(render(payload(offline="--offline" in argv)))
    print(OUT, OUT.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
