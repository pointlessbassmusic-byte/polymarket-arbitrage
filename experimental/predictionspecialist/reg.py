"""Pre-registration registry for the 15 min - 1 hour prediction specialist.

Append-only by convention and by check: `python3 reg.py check` fails if a registered
trial or a recorded result differs from the copy in the previous git commit.
`python3 reg.py render` writes REGISTRY.md. Verdicts are never edited; add a result row.
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
REG = HERE / "registry.json"


def load():
    return json.loads(REG.read_text())


def render():
    r = load()
    out = ["# Prediction specialist registry", "", r["note"], "",
           "| id | item | status | prior | claim |", "|---|---|---|---|---|"]
    for t in r["tests"]:
        out.append(f"| {t['id']} | {t['brief_item']} | {t['status']} | {t['prior']} | {t['claim']} |")
    for t in r["tests"]:
        out += ["", f"## {t['id']} {t['slug']}", "", f"Registered {t['registered_at']}. Parent: {t.get('parent') or 'none'}. Family: {t['family']}.", ""]
        for k, v in t["trial"].items():
            out.append(f"- **{k}**: {v}")
        for a in t.get("amendments", []):
            out += ["", f"*Amendment (before data)* {a}"]
        for x in t.get("results", []):
            out += ["", f"**Result {x['at']}: {x['verdict']}.** {x['summary']}"]
    (HERE / "REGISTRY.md").write_text("\n".join(out) + "\n")


def check():
    try:
        old = json.loads(subprocess.check_output(
            ["git", "show", "HEAD:experimental/predictionspecialist/registry.json"], cwd=HERE, stderr=subprocess.DEVNULL))
    except subprocess.CalledProcessError:
        return 0
    new = {t["id"]: t for t in load()["tests"]}
    bad = []
    for t in old["tests"]:
        n = new.get(t["id"])
        if n is None or n["trial"] != t["trial"] or n["claim"] != t["claim"]:
            bad.append(t["id"] + ": trial or claim changed")
        elif n.get("results", [])[: len(t.get("results", []))] != t.get("results", []):
            bad.append(t["id"] + ": an earlier result was edited")
    print("\n".join(bad) or "ok")
    return 1 if bad else 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "render"
    sys.exit(check() if cmd == "check" else render())
