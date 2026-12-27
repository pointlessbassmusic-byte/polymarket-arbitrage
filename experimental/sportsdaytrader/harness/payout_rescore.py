"""Writes copies of the history files holding final payouts only (changed ones replaced, unfinished ones dropped) and re-runs the scorers
behind SDT-028, 029, 030 arm 1, 031 and 032 on them.   python3 payout_rescore.py stored | final     (needs payout_audit.py read first)
Also shown by 'final': the winner by score for the unfinished rows whose score is complete, instead of dropping them ('byscore')."""
import json
import os
import shutil
import subprocess
import sys

from common import DATA
from payout_audit import HIST, P, by_score, doubtful

if __name__ == "__main__":
    how = sys.argv[1]
    S, base = json.loads(P.read_text()), DATA / "audit_tmp" / how
    shutil.rmtree(base, ignore_errors=True)
    for h, sp in HIST:
        src = DATA / h / f"prices-{sp}.jsonl"
        if not src.exists():
            continue
        (base / h).mkdir(parents=True, exist_ok=True)
        n = c = d = 0
        with (base / h / src.name).open("w") as f:
            for line in src.open():
                m = json.loads(line)
                if how != "stored" and doubtful(m):
                    st, v = S[m["slug"]]
                    if st == "MARKET_STATE_EXPIRED" and v is not None:
                        c += abs(v - m["long"]) > 1e-6
                        m["long"] = v
                    elif how == "byscore" and by_score(m) is not None:
                        m["long"], c = by_score(m), c + 1
                    else:
                        d += 1
                        continue
                n += 1
                f.write(json.dumps(m) + "\n")
        print(h, sp, "kept", n, "changed", c, "dropped", d)
    run = """import sys, runpy, pathlib, common
common.DATA = pathlib.Path(sys.argv[1]); sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name='__main__')"""
    for title, args, env in (("SDT-028", ["hist_score.py", "28"], {}), ("SDT-029", ["hist_score.py", "29"], {}), ("SDT-030 arm 1", ["rest_score.py"], {"HIST": "hist2"}),
                             ("SDT-031", ["form_score.py", "hist4"], {}), ("SDT-032", ["dbl_score.py"], {})):
        print("==", title, how, flush=True)
        subprocess.run([sys.executable, "-c", run, str(base), *args], env={**os.environ, **env})
    shutil.rmtree(base)
