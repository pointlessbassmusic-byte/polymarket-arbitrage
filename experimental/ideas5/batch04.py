"""Program 5 batch 4 scorer (batch04.md): batch 3's opening-range rule, unchanged, on SLV, IEF, USO."""
import batch03_lib as b3
from intraday5 import three, finish
for i, s in enumerate(["SLV", "IEF", "USO"], 1):
    x, both, none = b3.breakout(s)
    three(f"4.{i}", f"{s} opening-range breakout (09:30 bar, stop entry, exit 16:00); A gross, B net of 3 bp, C 2016-2020 gross",
          b3.part(x), b3.part(x, cost=3), b3.part(x, hi=b3.Y21),
          f"2021-2026 gross {b3.fmt(b3.part(x, lo=b3.Y21))}; {b3.legs(x)}; days with a break {len(x)} (both sides {both}, none {none})")
finish(4)
