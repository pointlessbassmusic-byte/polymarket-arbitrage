"""Fee formulas per contract, from the venues' own documents (see VENUE_FACTS.md)."""
def pmus_single_taker(p, theta=0.0695): return theta * p * (1 - p)
def pmus_combo_taker(p, theta=0.0695, new_term=True):
    f = p * (theta * (1 - p) + 0.06 * (1 - p) ** 4)
    return f + (0.60 * p ** 8 * p * (1 - p) if new_term else 0.0)
def pmus_combo_maker(p): return 0.03 * p * (1 - p)
def kalshi_taker(p, mult=1.0): return 0.07 * mult * p * (1 - p)
def kalshi_maker(p, mult=1.0): return 0.0175 * mult * p * (1 - p)
