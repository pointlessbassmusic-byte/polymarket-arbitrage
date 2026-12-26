"""Development: SDT-035's idea DURING play. First moment in a match when one side of the top of the book is 200+ shares and k times the other; back the
heavier side at its ask two ticks later (about 2 minutes), fee paid. Shown: lean over the later mid, held to the end, and the mid's move from the signal
over the next 5 minutes. Matches split at CUT. Every row is a variant."""
from explore_imbalance import stat
from explore_util import CUT, O, fee, load, ok

M = load()


def res(slug):
    y = O.get(slug)
    y = y.get("px") if isinstance(y, dict) else y
    return y if y in (0, 1) else None


if __name__ == "__main__":
    print("matches", len(M), "with a result", sum(res(s) is not None for s in M))
    for sp in ("tennis", "tt"):
        for k in (3, 10, 30):
            for thin in (0, 5):
                txt = f"{sp:6s} {k:2d}x thin>={thin}"
                for early in (True, False):
                    L, N, D = [], [], []
                    for slug, T in M.items():
                        y = res(slug)
                        if y is None or T[0]["sport"] != sp or (T[0]["t"] < CUT) != early:
                            continue
                        for i, r in enumerate(T[:-2]):
                            if not ok(r) or not r.get("bsz") or not r.get("asz") or not .05 <= (r["bid"] + r["ask"]) / 2 <= .95:
                                continue
                            hi, lo = max(r["bsz"], r["asz"]), min(r["bsz"], r["asz"])
                            if hi < 200 or hi < k * lo or lo < thin:
                                continue
                            up, e = r["bsz"] > r["asz"], T[i + 2]
                            if not ok(e) or e["t"] - r["t"] > 300:
                                continue
                            m0, m1 = (r["bid"] + r["ask"]) / 2, (e["bid"] + e["ask"]) / 2
                            px = e["ask"] if up else 1 - e["bid"]
                            L.append(y - m1 if up else m1 - y)
                            N.append((y if up else 1 - y) - px - fee(px))
                            f = next((q for q in T[i + 1:] if q["t"] >= r["t"] + 300 and ok(q)), None)
                            if f:
                                m5 = (f["bid"] + f["ask"]) / 2
                                D.append(m5 - m0 if up else m0 - m5)
                            break
                    n, a, t = stat(L)
                    _, b, u = stat(N)
                    _, c, v = stat(D)
                    txt += f" | n {n:4d} lean {100*a:+5.1f}c t {t:+4.1f} net {100*b:+5.1f}c t {u:+4.1f} 5min {100*c:+5.2f}c t {v:+4.1f}"
                print(txt)
