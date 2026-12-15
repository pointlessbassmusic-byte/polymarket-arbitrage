"""Assemble and pre-register a web sweep from its per-lane files, before any candidate is run.

A sweep directory holds, per lane <key>: <key>.research.json (candidates, proposed concepts, data sources),
<key>.verify.json (the adversarial verifier's row per candidate: keep / fix / drop with a final registration text,
checked concepts, and what the lane should change elsewhere) and <key>.md (the knowledge file).

  python3 mandel/theories/register_web_sweep.py assemble <dir> <YYYY-MM-DD>   # writes the record and the A-files
  python3 mandel/theories/register_web_sweep.py register <YYYY-MM-DD>         # theories + ledger rows, from the record

assemble writes mandel/knowledge/adjacent/web_sweep_<date>.json (every candidate, kept or dropped, with reasons) and
copies each lane's markdown to the next free adjacent/A<n>-web-sweep-<key>.md. A lane without a verifier file is left
out and named: an unverified candidate is never registered. register turns every kept or fixed row into a theory
('untested' when testable now, else 'blocked' with the missing data named) and appends one theory.preregistered row
each; a slug already in the registry is skipped. Dropped rows stay in the record only. Nothing here runs a test.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402
from mandel.paths import MANDEL_ROOT  # noqa: E402

ADJ = MANDEL_ROOT / "knowledge" / "adjacent"
KINDS = {"underlying-strategy", "options-strategy", "volatility", "flow", "market-structure"}
FINAL_KEYS = ("claim", "statistic", "null", "procedure", "data", "min_n", "pass", "controls")


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")[:70]


def _load(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError) as e:
        print(f"   {p.name}: not usable ({type(e).__name__}: {e})")
        return None


def assemble(src: Path, day: str) -> Path:
    out = ADJ / f"web_sweep_{day}.json"
    if out.exists():
        raise SystemExit(f"{out} exists: a sweep record is written once; use another date or a new lane directory")
    nxt = max([int(m.group(1)) for f in ADJ.glob("A*.md") if (m := re.match(r"A(\d+)-", f.name))] or [0]) + 1
    clusters, skipped = [], []
    for rf in sorted(src.glob("*.research.json")):
        key = rf.name[:-len(".research.json")]
        research, verify, md = _load(rf), _load(src / f"{key}.verify.json") if (src / f"{key}.verify.json").exists() else None, src / f"{key}.md"
        if not research or not verify or not md.exists() or not isinstance(verify.get("rows"), list):
            skipped.append(key)
            continue
        name = f"A{nxt}-web-sweep-{_slug(key)}.md"
        (ADJ / name).write_text(md.read_text())
        nxt += 1
        clusters.append({"cluster": key, "title": research.get("title"), "research": research, "verify": verify, "knowledge_file": name})
    out.write_text(json.dumps({"generated": day, "note": (
        "Web sweep: per lane, research (candidates with sources and a proposed test) then an adversarial verifier's row per "
        "candidate (keep / fix / drop, sources re-opened, duplicates and look-ahead checked). Dropped rows keep their reasons. "
        "Lanes with no verifier file were left out: " + (", ".join(skipped) or "none")), "clusters": clusters}, indent=1) + "\n")
    print(f"{out.name}: {len(clusters)} lanes" + (f"; left out (no verifier): {', '.join(skipped)}" if skipped else ""))
    return out


def rows(sweep: dict):
    for c in sweep["clusters"]:
        research = {r.get("name"): r for r in c["research"].get("candidates", [])}
        for v in c["verify"]["rows"]:
            yield c["cluster"], v, research.get(v.get("name"), {})


def register(day: str) -> None:
    sweep = json.loads((ADJ / f"web_sweep_{day}.json").read_text())
    reg = json.load(open(REGISTRY))
    slugs = {t["slug"] for t in reg["theories"]}
    led, out, dropped, bad = Ledger(), [], 0, 0
    for cluster, v, r in rows(sweep):
        if v.get("decision") not in ("keep", "fix"):
            dropped += 1
            continue
        f = v.get("final") or {}
        if any(not f.get(k) for k in FINAL_KEYS):
            print(f"skip {v.get('name')}: the verifier's final text lacks {[k for k in FINAL_KEYS if not f.get(k)]}")
            bad += 1
            continue
        slug = _slug(f.get("slug") or v["name"])
        if slug in slugs:
            print(f"skip {slug}: slug already registered")
            continue
        tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
        claim = str(f["claim"]).strip()
        try:
            min_n = int(f["min_n"])
        except (TypeError, ValueError):
            print(f"skip {slug}: min_n is not a number")
            bad += 1
            continue
        trial = {"statistic": f["statistic"], "null": f["null"], "procedure": f["procedure"], "data": f["data"],
                 "min_n": min_n, "pass": f["pass"], "controls": f["controls"]}
        testable = bool(v.get("testable_now"))
        sources = [s.get("url") for s in r.get("sources", []) if isinstance(s, dict) and s.get("url")]
        reg["theories"].append({
            "id": tid, "slug": slug, "kind": f.get("kind") if f.get("kind") in KINDS else "market-structure", "claim": claim,
            "origin": [f"web sweep {day} ({cluster}): {v['name']}"] + sources[:4], "trial": trial, "experiments": [],
            "testable_now": testable, "status": "untested" if testable else "blocked",
            "blocked_on": "" if testable else (v.get("missing_data") or r.get("missing_data") or "data not archived"),
            "results": [], "parent": v.get("duplicate_of") or "",
            "web_sweep": {"cluster": cluster, "evidence_quality": r.get("evidence_quality"), "replication": r.get("replication"),
                          "extends": r.get("extends"), "venue": r.get("us_legal_venue"), "prior": v.get("prior"),
                          "consistency": v.get("consistency"), "priority": v.get("priority"), "learnings": v.get("learnings"),
                          "verifier": {k: v.get(k) for k in ("decision", "source_verified", "replication_concerns", "data_notes",
                                                             "lookahead_risks", "reason")}},
            "notes": f"pre-registered from the {day} web sweep before any run; the adversarial verifier's notes are in web_sweep."})
        led.append("theory.preregistered", {"id": tid, "from": f"web sweep {day} ({cluster})", "hash": hashlib.sha256(json.dumps(
            {"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16], "known_days": 0,
            "basis": f"web-sweep-{day}"}, actor="mandel")
        slugs.add(slug)
        out.append((tid, slug, "untested" if testable else "blocked"))
    save_registry(reg)
    for o in out:
        print(*o)
    print(f"{len(out)} registered, {dropped} dropped by the verifier, {bad} without a usable final text")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "assemble":
        assemble(Path(sys.argv[2]), sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == "register":
        register(sys.argv[2])
    else:
        raise SystemExit(__doc__)
