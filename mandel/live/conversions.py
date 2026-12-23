"""Conversions: which supported results have reached a forward, paper or live arm, and which have not.

A supported backtest is not money. A result is counted as converted when a forward arm in ``tracker.MANDEL_TESTS``
names it in its lineage (the arm's ``parent`` and ``origin`` ids, followed to any depth through other theories).
Everything supported and not converted is the backlog; the report groups it so the next conversion can be chosen.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REGISTRY = Path(__file__).resolve().parents[1] / "theories" / "registry.json"
MAP = Path(__file__).resolve().parent / "conversion_map.json"
_TID = re.compile(r"T-\d+")


def _lineage_ids(t: dict) -> set:
    out = set(_TID.findall(str(t.get("parent") or "")))
    for o in t.get("origin") or []:
        out |= set(_TID.findall(str(o)))
    return out - {t["id"]}


def conversions(theories: list, arms: dict, cmap: dict | None = None) -> dict:
    """``cmap`` (conversion_map.json) adds the hand judgements the lineage cannot see: supported results an arm already
    tests under another id (``same_edge_as_arm``), supported results a child's arm holds (``held_by_child``), supported
    results that are findings, not trades (``not_a_trade``: nulls, descriptions, rankings), and supported results with
    no venue path (``research_only``: the result is about an underlying, and no registered test prices it on a venue).

    ``not_same_edge`` takes an arm off a result it only descends from: its lineage names the result, but it trades
    another market, so its record, good or bad, is no evidence on it.

    Findings and research-only results leave the backlog. Both are listed in ``findings``, each with its ``stage``
    ('finding' or 'research only'), so converted + backlog + findings is still every supported result; the
    research-only ones are also listed alone. An arm wins over either note, and 'finding' wins over 'research only'."""
    cmap = cmap or {}
    by = {t["id"]: t for t in theories}
    reached: dict[str, set] = {}
    for arm, e in (cmap.get("same_edge_as_arm") or {}).items():
        if arm in arms:
            for tid in e.get("theories", []):
                reached.setdefault(tid, set()).add(arm)
    for arm in arms:
        seen, todo = set(), [arm]
        while todo:
            x = todo.pop()
            if x in seen or x not in by:
                continue
            seen.add(x)
            todo.extend(_lineage_ids(by[x]))
        for x in seen:
            reached.setdefault(x, set()).add(arm)
    for arm, e in (cmap.get("not_same_edge") or {}).items():       # ancestry only: the arm trades another market
        for tid in e.get("theories", []):
            reached.get(tid, set()).discard(arm)
    reached = {k: v for k, v in reached.items() if v}
    sup = [t for t in theories if t.get("status") == "supported"]
    conv = [{"id": t["id"], "slug": t["slug"], "arms": sorted(reached[t["id"]]),
             "modes": sorted({arms[a]["mode"] for a in reached[t["id"]]})} for t in sup if t["id"] in reached]
    nat = cmap.get("not_a_trade") or {}
    child = cmap.get("held_by_child") or {}
    conv += [{"id": t["id"], "slug": t["slug"], "arms": [child[t["id"]]["arm"]], "modes": ["child"]} for t in sup
             if t["id"] not in reached and t["id"] in child]
    reached = {**reached, **{k: {v["arm"]} for k, v in child.items() if k not in reached}}
    research = cmap.get("research_only") or {}
    back = [{"id": t["id"], "slug": t["slug"], "kind": t.get("kind", "")} for t in sup
            if t["id"] not in reached and t["id"] not in nat and t["id"] not in research]
    findings = [{"id": t["id"], "slug": t["slug"], "why": nat[t["id"]] if t["id"] in nat else research[t["id"]],
                 "stage": "finding" if t["id"] in nat else "research only"}
                for t in sup if t["id"] not in reached and (t["id"] in nat or t["id"] in research)]
    return {"supported": len(sup), "converted": len(conv), "live": sum(1 for c in conv if "live" in c["modes"]),
            "arms": len(arms), "converted_rows": conv, "backlog": back, "findings": findings,
            "research_only": [f for f in findings if f["stage"] == "research only"],
            "tradeable": len(sup) - len(findings)}


def load() -> dict:
    from mandel.live.tracker import MANDEL_TESTS
    with REGISTRY.open() as fh:
        return conversions(json.load(fh)["theories"], MANDEL_TESTS, json.loads(MAP.read_text()) if MAP.exists() else None)


def render(c: dict) -> str:
    research = c.get("research_only", [])
    head = (f"supported {c['supported']}  converted {c['converted']} (reaching a live arm: {c['live']})  "
            f"forward arms {c['arms']}  backlog {len(c['backlog'])}  "
            f"findings that are not trades {len(c.get('findings', [])) - len(research)}  research only {len(research)}")
    lines = [head, "", "converted:"]
    lines += [f"  {r['id']:6} {r['slug'][:52]:52} -> {', '.join(r['arms'])} [{'/'.join(r['modes'])}]" for r in c["converted_rows"]]
    lines += ["", "backlog (supported, no forward arm), by kind:"]
    kinds: dict[str, list] = {}
    for r in c["backlog"]:
        kinds.setdefault(r["kind"] or "?", []).append(r)
    for k in sorted(kinds, key=lambda k: -len(kinds[k])):
        lines.append(f"  {k} ({len(kinds[k])}): " + ", ".join(r["id"] for r in kinds[k]))
    if research:
        lines += ["", "research only (supported, no venue path):"]
        lines += [f"  {r['id']:6} {r['slug'][:52]:52} {r['why']}" for r in research]
    return "\n".join(lines)
