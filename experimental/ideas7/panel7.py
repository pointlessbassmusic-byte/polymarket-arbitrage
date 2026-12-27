"""Program 7 price panel: sessions x names, adjusted closes and dollar volume; cached as npz (git-ignored)."""
import gzip, json, os, sys
import numpy as np
MY = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(MY, "data"); P6 = os.path.join(os.path.dirname(MY), "ideas6", "data")
CACHE = os.path.join(D, "panel.npz")


def build():
    spy = {}
    for l in gzip.open(os.path.join(P6, "alpaca_cef_daily.jsonl.gz"), "rt"):
        if l.startswith('["SPY"'):
            s, d, o, c, v = json.loads(l); spy[d] = c
    days = sorted(d for d in spy if d >= "2017-06-01"); ix = {d: i for i, d in enumerate(days)}; names = json.load(open(os.path.join(D, "names.json"))); sy = {s: j for j, s in enumerate(names)}
    P = np.full((len(days), len(names)), np.nan, np.float32); V = np.zeros_like(P)
    for f in (os.path.join(P6, "alpaca_events_daily.jsonl.gz"), os.path.join(D, "alpaca_analyst_daily.jsonl.gz")):
        for l in gzip.open(f, "rt"):
            s, d, c, v = json.loads(l); i = ix.get(d); j = sy.get(s)
            if i is not None and j is not None:
                P[i, j] = c; V[i, j] = c * v
    for j in range(len(names)):                              # a symbol that comes back after more than 15 sessions is another company
        k = np.where(np.isfinite(P[:, j]))[0]; g = np.where(np.diff(k) > 15)[0]
        if len(g):                                           # keep the longest stretch
            b = np.concatenate([[0], g + 1, [len(k)]]); L = np.diff(b); q = int(L.argmax()); mask = np.ones(len(days), bool); mask[k[b[q]]:k[b[q + 1] - 1] + 1] = False; P[mask, j] = np.nan; V[mask, j] = 0
    H = np.isfinite(P); F = P.copy()
    for i in range(1, len(days)):
        F[i] = np.where(H[i], P[i], F[i - 1])
    np.savez(CACHE, F=F, H=H, V=V, S=np.array([spy[d] for d in days]), days=np.array(days), names=np.array(names)); print("panel", F.shape, "names with prices", int(H.any(0).sum()))


def load():
    if not os.path.exists(CACHE):
        build()
    z = np.load(CACHE); return {k: z[k] for k in z.files}


if __name__ == "__main__":
    build()
