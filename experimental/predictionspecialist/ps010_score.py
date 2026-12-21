"""PS-010 score: PS-008's method on the daily programs, fills marked to the mid 30 minutes later."""
import os
from pathlib import Path

import ps008_score as s

s.D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps010"
s.DT = 30.0
s.H = 1800
# program -> (daily pool $, target size, discount factor, max spread, markets sharing the pool at one time)
s.PROG = {"btc_updown_1d": (400, 10000, 0.3, 0.03, 1), "alt_updown_1d": (150, 2000, 0.3, 0.05, 3), "gold_updown_1d": (1000, 5000, 0.3, 0.03, 1),
          "silver_updown_1d": (750, 3000, 0.3, 0.03, 1), "wti_updown_1d": (500, 2500, 0.3, 0.03, 1), "natgas_updown_1d": (250, 1250, 0.3, 0.03, 1),
          "btc_above_day": (500, 1500, 0.4, 0.05, 75), "alt_above_day": (175, 500, 0.4, 0.05, 50)}
s.load = lambda: ({}, s.load_books())
if __name__ == "__main__":
    s.main()
