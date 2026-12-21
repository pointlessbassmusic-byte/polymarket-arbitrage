"""Append-only ledger for optionsdesk. A row is never edited; a later row supersedes. Each row carries the hash of the
previous row, so an edit or a removed row shows up in `python harness/ledger.py verify`."""
import hashlib, json, sys, os
from datetime import datetime, timezone

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "LEDGER.jsonl")


def rows():
    return [json.loads(l) for l in open(PATH)] if os.path.exists(PATH) else []


def _h(prev, kind, body):
    return hashlib.sha256(json.dumps([prev, kind, body], sort_keys=True).encode()).hexdigest()[:16]


def append(kind, body):
    rs = rows()
    prev = rs[-1]["hash"] if rs else ""
    row = {"n": len(rs) + 1, "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "kind": kind, "body": body,
           "prev": prev, "hash": _h(prev, kind, body)}
    with open(PATH, "a") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")
    return row


def verify():
    prev = ""
    for r in rows():
        assert r["prev"] == prev and r["hash"] == _h(prev, r["kind"], r["body"]), f"row {r['n']} broken"
        prev = r["hash"]
    return len(rows())


if __name__ == "__main__":
    print("rows ok:", verify())
