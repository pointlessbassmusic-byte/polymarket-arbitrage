"""PS-013 score: fade the previous 15-minute window at the next open, priced at ONE stored minute point (no
worse-of-two rule). Uses the PS-012 sample and split. Usage: python3 ps013_score.py fit | holdout"""
import json
import subprocess
import sys
from datetime import datetime, timezone

import ps012_score as s

SEL = s.HERE / "ps013_selected.json"
CELLS = ("P1_fade", "P3_fade", "P7_fade", "P7b_fade")
FEES = {"0.0695 (API)": 0.0695, "0.0209 (API with the 70% rebate, ends 2026-12-31)": 0.0695 * 0.3, "0.11 (app tier 1)": 0.11}


def rows(dt, big, coef):
    fee = lambda p: coef * p * (1 - p)
    out = {}
    for cell, k, side, d in s.signals(dt, {}, big):
        base = cell.rsplit("_d", 1)[0]
        if base not in CELLS:
            continue
        for st in (0, 60):                       # the stored point stamped at the open, and one minute later
            pt = dt.w[k]["ph"].get(st)
            if not pt:
                continue
            p = pt[0] if side == "yes" else pt[1]           # ask of the wanted side
            q = 1 - (pt[1] if side == "yes" else pt[0])     # bid of the wanted side
            win = dt.w[k]["up"] == (side == "yes")
            out.setdefault(f"{base}_t{st}", []).append(dict(T=k[1] + 900, p=p, q=q, win=win, ret=win - p - fee(p), mk=win - q))
    return out


def show(tab, mark=()):
    for cell in sorted(tab):
        x = tab[cell]
        n = len(x)
        print(f"  {cell:14s}{'*' if cell in mark else ' '} taker {s.fmt(s.stat([(r['ret'], r['T']) for r in x]))} | ask {sum(r['p'] for r in x)/n:.4f} win {sum(r['win'] for r in x)/n:.4f}"
              f" | maker if every bid filled (upper bound) {s.fmt(s.stat([(r['mk'], r['T']) for r in x]))}")


def main(mode):
    T0 = int(datetime(2026, 10, 16, tzinfo=timezone.utc).timestamp())
    T1 = int(datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp())
    big = json.loads((s.HERE / "ps012_selected.json").read_text())["big"]   # thresholds fixed on fit days by PS-012
    if mode == "fit":
        dt = s.Data(T0, s.SPLIT)
        sel = []
        for name, coef in FEES.items():
            tab = rows(dt, big, coef)
            if coef == 0.0695:
                sel = sorted(c for c, x in tab.items() if (lambda z: z and z[2] > 0 and z[4] >= 2.0)(s.stat([(r["ret"], r["T"]) for r in x])))
            print(f"\nFIT fee {name}")
            show(tab, sel)
        SEL.write_text(json.dumps(dict(selected=sel), indent=1))
        print("\nselected at fee 0.0695:", sel)
    else:
        dirty = subprocess.run(["git", "status", "--porcelain", "--", str(SEL)], cwd=s.HERE, capture_output=True, text=True).stdout.strip()
        inhead = subprocess.run(["git", "cat-file", "-e", "HEAD:experimental/predictionspecialist/ps013_selected.json"], cwd=s.HERE).returncode == 0
        if dirty or not inhead:
            sys.exit("commit ps013_selected.json first")
        sel = json.loads(SEL.read_text())["selected"]
        dt = s.Data(s.SPLIT - 3600, T1)
        ws = sorted({w for _, w in dt.w if w >= s.SPLIT})
        half = ws[len(ws) // 2] + 900
        for name, coef in FEES.items():
            tab = {c: [r for r in x if r["T"] > s.SPLIT + 900] for c, x in rows(dt, big, coef).items()}
            print(f"\nHOLD-OUT fee {name} (* = selected on fit days at 0.0695)")
            show(tab, sel)
            for c in sorted(tab):
                x = tab[c]
                print(f"     {c}: first half {s.fmt(s.stat([(r['ret'], r['T']) for r in x if r['T'] <= half]))} | second half {s.fmt(s.stat([(r['ret'], r['T']) for r in x if r['T'] > half]))}")


if __name__ == "__main__":
    main(sys.argv[1])
