"""Program 5 loader: program 4's intraday helpers, recording into ideas5/results.json with a joint BH over programs 1-4."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ideas4"))
import intraday as _i
from intraday import *   # noqa: F401,F403
sys.path.insert(0, HERE)
import lib5


def finish(batch):
    a = lib5.record(batch, _i.rows)
    for r in _i.rows:
        print(r["id"], r["idea"][:70], "|", r["stat"], f"| p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail")
        if r.get("reported"):
            print("     reported:", r["reported"])
    print("program 5 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
