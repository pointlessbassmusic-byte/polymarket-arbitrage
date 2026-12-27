"""SDT-018's head-to-head tag joined on the venue's player ids. Does joining on normalized names give another answer? (Mandel, 27 Dec 2026.)
python3 h2h_names.py     needs data/tt (ledger, results) and the match lists in data/hist and data/hist3 for the names"""
import difflib
import json
import re
import unicodedata
from collections import defaultdict

from common import DATA

J = lambda p: [json.loads(x) for x in (DATA / p).open()]


def norm(s):
    """Lower case, no accents, "Last, First" and word order folded, so 'Lange, Anna' and 'Anna Lange' agree."""
    s = "".join(c for c in unicodedata.normalize("NFKD", s.replace("ł", "l").replace("Ł", "L")) if not unicodedata.combining(c)).lower()
    return " ".join(sorted(re.findall(r"[a-z0-9]+", s)))


def pair(title):
    a, b = re.split(r"\s+vs\.?\s+", title, maxsplit=1)
    return norm(a), norm(b)


def main():
    lists = defaultdict(list)
    for h in ("hist", "hist3"):
        for m in J(f"{h}/matches.jsonl"):
            if m["sport"] == "tt":
                lists[m["lg"], m["fin"], (m["score"] or "").strip()].append(m["title"])
    res = list({r["id"]: r for r in J("tt/results.jsonl")}.values())
    ids, lgs, M, idM, named = defaultdict(set), defaultdict(set), defaultdict(list), defaultdict(list), 0
    for r in res:
        idM[frozenset((r["a"], r["b"]))].append((r["t"], r["a"] if r["a_won"] else r["b"]))
        t = lists.get((r["lg"], r["t"], r["score"].strip()), [])
        if len(t) != 1:
            continue
        named += 1
        a, b = pair(t[0])
        for i, n in ((r["a"], a), (r["b"], b)):
            ids[n].add(i)
            lgs[i].add(r["lg"])
        M[frozenset((a, b))].append((r["t"], a if r["a_won"] else b))
    print(f"results {len(res)}, with a name {named}; names {len(ids)}, ids {len(lgs)}, ids seen in 2+ leagues {sum(len(v) > 1 for v in lgs.values())}, "
          f"names with 2+ ids {sum(len(v) > 1 for v in ids.values())}")
    N = sorted(ids)
    near = [(a, b) for i, a in enumerate(N) for b in N[i + 1:] if a[0] == b[0] and abs(len(a) - len(b)) < 3 and ids[a] != ids[b]
            and difflib.SequenceMatcher(None, a, b).ratio() > .92]
    print("near-same names under different ids:", len(near), near[:12])
    E = {}
    rows, dogs = [], 0
    for r in J("tt/ledger.jsonl"):
        if r["event"] == "enter":
            E[r["slug"]] = r
            continue
        rows.append(E[r["slug"]])
        dogs += r["tags"]["dog"]
        if dogs == 100:
            break
    cell = lambda n, s: "none" if n < 5 else "live" if s >= .4 else "poor"
    same = diff = 0
    for e in rows:
        p = pair(e["title"])
        W = [w for t, w in M.get(frozenset(p), []) if t < e["t"]]
        n, own = len(W), p[0] if e["side"] == "long" else p[1]
        s = sum(w == own for w in W) / n if n else None
        a, b = cell(e["tags"]["h2h_n"], e["tags"]["h2h_share"]), cell(n, s)
        same, diff = same + (a == b), diff + (a != b)
        if a != b or n > e["tags"]["h2h_n"]:
            print("  ", e["title"], "by id", e["tags"]["h2h_n"], e["tags"]["h2h_share"], "by name", n, None if s is None else round(s, 3), a, "->", b)
    print(f"verdict trades {len(rows)}: same head-to-head cell {same}, different {diff}")


if __name__ == "__main__":
    main()
