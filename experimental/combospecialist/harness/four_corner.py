"""Four-corner check: the four exhaustive combos of two two-way markets. usage: four_corner.py x1 x2 x3 x4 (payouts)"""
import sys
x = [float(v) for v in sys.argv[1:5]]; c = [1 / v for v in x]; s = sum(c)
print("cost of each per $1 of payout:", ", ".join(f"{v:.4f}" for v in c))
print(f"cost of a certain $1: {s:.4f}  ->  " + (f"buying all four loses {100*(s-1)/s:.1f}% of the outlay" if s >= 1 else f"buying all four locks in {100*(1-s)/s:.1f}% on paper: look for the leak first"))
