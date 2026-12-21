"""Description only (after scoring; not a test): is 5.1's run-up the announcement jump or a tradeable drift after it?"""
import json
exec(open("batch05.py").read().split("neg = lambda")[0])
out = {}
gap = []
for era, y0, y1 in (("2016-2020", 2016, 2020), ("2021-2026", 2021, 2026)):
    ann_jump, post, lead = [], [], []
    for e in ev:
        sym = e.get("added_ticker"); i = eff_index(e); a = e.get("announced")
        if not sym or i is None or not a or not (y0 <= cal[i].year <= y1):
            continue
        ad = dt.date.fromisoformat(a); ia = next((ixc[c] for c in cal if c >= ad), None)   # announcements come after the close
        if ia is None or ia >= i:
            continue
        lead.append(i - ia)
        j = window(sym, ia, ia + 1)            # close of announcement day -> next close: the jump (not tradeable ahead)
        p = window(sym, ia + 1, i - 1) if ia + 1 < i - 1 else None    # buy at the close after the jump, sell at the close before the effective date
        if j is not None:
            ann_jump.append(j)
        if p is not None:
            post.append(p)
    out[era] = {"events": len(lead), "median sessions from announcement to effective date": float(np.median(lead)) if lead else None,
                "announcement jump (close to next close) bp, t, n": [round(z, 2) for z in mt(ann_jump)] if len(ann_jump) > 2 else None,
                "tradeable drift (close after the jump to close before effective) bp, t, n": [round(z, 2) for z in mt(post)] if len(post) > 2 else None}
json.dump(out, open("batch05_check51.json", "w"), indent=1); print(json.dumps(out, indent=1))
