"""Keeps the keyless forward recorders running for one two-hour task slot. Starts any recorder that is not
running, each for the time left in the slot, so one relaunch of this script restarts all of them.
Recorders only read public data; nothing here places an order."""
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
DATA = Path(os.environ["PS_DATA_DIR"])
RECS = ["ps006_record.py", "ps007_record.py", "ps008_record.py", "ps010_record.py", "ps016_shadow.py", "ps017_record.py", "ps037_record.py"]
end = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 1.96) * 3600
kids = {}
while time.time() < end - 400:
    for r in RECS:
        if r in kids and kids[r].poll() is None:
            continue
        if subprocess.run(["pgrep", "-f", f"python3 -u {r}"], capture_output=True).stdout.strip():
            continue   # an earlier launch of this recorder is still running
        left = (end - time.time()) / 3600 - 0.02
        if left < 0.35:
            continue
        log = open(DATA / (r.split("_")[0] + ".log"), "a")
        kids[r] = subprocess.Popen(["python3", "-u", r, f"{left:.3f}"], cwd=HERE, stdout=log, stderr=log)
        print(time.strftime("%H:%M:%S"), "started", r, f"{left:.2f}h", flush=True)
    time.sleep(30)
for k in kids.values():
    try:
        k.wait(timeout=max(1, end - time.time() + 60))
    except subprocess.TimeoutExpired:
        pass
print("finished", flush=True)
