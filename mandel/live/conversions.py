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
    """``cmap`` (conversion_map.json) adds two hand judgements the lineage cannot see: supported results an arm already
    tests under another id (``same_edge_as_arm``), and supported results that are findings, not trades
    (``not_a_trade``: nulls, descriptions, rankings). Findings leave the backlog; they are listed apart."""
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
    sup = [t for t in theories if t.get("status") == "supported"]
    conv = [{"id": t["id"], "slug": t["slug"], "arms": sorted(reached[t["id"]]),
             "modes": sorted({arms[a]["mode"] for a in reached[t["id"]]})} for t in sup if t["id"] in reached]
    nat = cmap.get("not_a_trade") or {}
    child = cmap.get("held_by_child") or {}
    conv += [{"id": t["id"], "slug": t["slug"], "arms": [child[t["id"]]["arm"]], "modes": ["child"]} for t in sup
             if t["id"] not in reached and t["id"] in child]
    reached = {**reached, **{k: {v["arm"]} for k, v in child.items() if k not in reached}}
    back = [{"id": t["id"], "slug": t["slug"], "kind": t.get("kind", "")} for t in sup
            if t["id"] not in reached and t["id"] not in nat]
    findings = [{"id": t["id"], "slug": t["slug"], "why": nat[t["id"]]} for t in sup if t["id"] not in reached and t["id"] in nat]
    return {"supported": len(sup), "converted": len(conv), "live": sum(1 for c in conv if "live" in c["modes"]),
            "arms": len(arms), "converted_rows": conv, "backlog": back, "findings": findings,
            "tradeable": len(sup) - len(findings)}


def load() -> dict:
    from mandel.live.tracker import MANDEL_TESTS
    with REGISTRY.open() as fh:
        return conversions(json.load(fh)["theories"], MANDEL_TESTS, json.loads(MAP.read_text()) if MAP.exists() else None)


def render(c: dict) -> str:
    head = (f"supported {c['supported']}  converted {c['converted']} (reaching a live arm: {c['live']})  "
            f"forward arms {c['arms']}  backlog {len(c['backlog'])}  findings that are not trades {len(c.get('findings', []))}")
    lines = [head, "", "converted:"]
    lines += [f"  {r['id']:6} {r['slug'][:52]:52} -> {', '.join(r['arms'])} [{'/'.join(r['modes'])}]" for r in c["converted_rows"]]
    lines += ["", "backlog (supported, no forward arm), by kind:"]
    kinds: dict[str, list] = {}
    for r in c["backlog"]:
        kinds.setdefault(r["kind"] or "?", []).append(r)
    for k in sorted(kinds, key=lambda k: -len(kinds[k])):
        lines.append(f"  {k} ({len(kinds[k])}): " + ", ".join(r["id"] for r in kinds[k]))
    return "\n".join(lines)
