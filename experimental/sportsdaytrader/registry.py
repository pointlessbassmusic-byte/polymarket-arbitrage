#!/usr/bin/env python3
"""Append-only pre-registration registry for sportsdaytrader.

Rows live in registry.jsonl, one JSON object per line, hash-chained: each row
carries the sha256 of the row before it, so a silent edit or deletion breaks
`verify`. A `prereg` row also pins the sha256 of its markdown document under
prereg/, so the registered text cannot drift after the data is seen. Verdicts
and amendments are new rows; nothing is ever rewritten.

  python3 registry.py register SDT-001 prereg/SDT-001_post_final_carry.md --prior 0.15 --item 1
  python3 registry.py amend    SDT-001 "why" [--doc prereg/SDT-001_amend1.md]
  python3 registry.py verdict  SDT-001 FAIL "one-line result" --n 412 --t -1.3 --doc reports/SDT-001.md
  python3 registry.py list
  python3 registry.py verify

The git commit that adds a prereg row is the public timestamp: it must land
(pushed) before the harness for that test fetches any test data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG = HERE / "registry.jsonl"
VERDICTS = ("PASS", "FAIL", "INCONCLUSIVE", "BLOCKED")
KINDS = ("prereg", "amendment", "verdict")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _row_hash(row: dict) -> str:
    body = {k: v for k, v in row.items() if k != "hash"}
    return _sha(json.dumps(body, sort_keys=True, separators=(",", ":")).encode())


def load(path: Path = LOG) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _doc_hash(rel: str, root: Path = HERE) -> str:
    return _sha((root / rel).read_bytes())


def append(kind: str, test_id: str, payload: dict, path: Path = LOG, root: Path = HERE) -> dict:
    assert kind in KINDS
    rows = load(path)
    ids = {r["id"] for r in rows if r["kind"] == "prereg"}
    if kind == "prereg" and test_id in ids:
        raise SystemExit(f"{test_id} is already registered; amend it, never re-register")
    if kind != "prereg" and test_id not in ids:
        raise SystemExit(f"{test_id} has no prereg row; register before amending or judging")
    if payload.get("doc"):
        payload["doc_sha256"] = _doc_hash(payload["doc"], root)
    row = {"seq": len(rows) + 1, "kind": kind, "id": test_id,
           "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "prev": rows[-1]["hash"] if rows else "0" * 64, **payload}
    row["hash"] = _row_hash(row)
    with path.open("a") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")
    return row


def verify(path: Path = LOG, root: Path = HERE) -> list[str]:
    """Problems found; empty means the chain and every pinned prereg doc hold."""
    bad, prev = [], "0" * 64
    for i, r in enumerate(load(path), 1):
        if r.get("seq") != i:
            bad.append(f"row {i}: seq {r.get('seq')}")
        if r.get("prev") != prev:
            bad.append(f"row {i}: chain broken")
        if _row_hash(r) != r.get("hash"):
            bad.append(f"row {i}: row edited after it was written")
        prev = r.get("hash", "")
        if r["kind"] == "prereg":
            try:
                if _doc_hash(r["doc"], root) != r["doc_sha256"]:
                    bad.append(f"row {i}: {r['doc']} changed after registration")
            except FileNotFoundError:
                bad.append(f"row {i}: {r['doc']} missing")
    return bad


def status(rows: list[dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in rows:
        s = out.setdefault(r["id"], {"verdicts": [], "amendments": 0})
        if r["kind"] == "prereg":
            s.update(title=r.get("title", ""), prior=r.get("prior"), item=r.get("item"), registered=r["ts"])
        elif r["kind"] == "amendment":
            s["amendments"] += 1
        else:
            s["verdicts"].append(r)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("register"); p.add_argument("id"); p.add_argument("doc")
    p.add_argument("--prior", type=float, required=True, help="own prior that the test passes")
    p.add_argument("--item", default="", help="brief item number")
    p.add_argument("--family", type=int, default=1, help="number of variants in the family")
    p = sub.add_parser("amend"); p.add_argument("id"); p.add_argument("why"); p.add_argument("--doc")
    p = sub.add_parser("verdict"); p.add_argument("id"); p.add_argument("verdict", choices=VERDICTS)
    p.add_argument("result"); p.add_argument("--n", type=int); p.add_argument("--t", type=float)
    p.add_argument("--doc")
    sub.add_parser("list"); sub.add_parser("verify")
    a = ap.parse_args(argv)
    if a.cmd == "register":
        title = (HERE / a.doc).read_text().splitlines()[0].lstrip("# ").strip()
        r = append("prereg", a.id, {"doc": a.doc, "title": title, "prior": a.prior, "item": a.item,
                                    "family": a.family})
    elif a.cmd == "amend":
        r = append("amendment", a.id, {"why": a.why, **({"doc": a.doc} if a.doc else {})})
    elif a.cmd == "verdict":
        r = append("verdict", a.id, {"verdict": a.verdict, "result": a.result, "n": a.n, "t": a.t,
                                     **({"doc": a.doc} if a.doc else {})})
    elif a.cmd == "verify":
        bad = verify()
        print("\n".join(bad) if bad else f"ok: {len(load())} rows, chain and prereg docs intact")
        return 1 if bad else 0
    else:
        for tid, s in status(load()).items():
            v = s["verdicts"][-1] if s["verdicts"] else None
            print(f"{tid}  item {s.get('item') or '-':<3} prior {s.get('prior')}  "
                  f"{(v['verdict'] if v else 'OPEN'):<12} {s.get('title','')}")
            for v in s["verdicts"]:
                print(f"    {v['ts']} {v['verdict']}: {v['result']} (n={v.get('n')}, t={v.get('t')})")
        return 0
    print(json.dumps(r, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
