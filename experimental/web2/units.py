"""Item 4: every tracker carries a unit class; pooling refuses to mix classes it is not told are comparable."""

UNIT_CLASS = {
    "T-549/QQQ": "return", "T-549/IWM": "return", "T-332": "return", "T-59": "return",
    "T-345/entry-close": "return", "T-345/prev-close": "return", "T-349": "return",
    "T-574/FRED": "return", "T-574/IEF": "return", "T-574/TLT": "return",
    "T-48": "variance_pnl", "T-50": "variance_pnl", "T-63": "variance_pnl", "T-64": "variance_pnl", "T-49": "variance_pnl",
    "T-246": "variance_pnl", "T-540": "variance_pnl", "T-175": "variance_pnl", "T-244": "variance_pnl", "T-271": "variance_pnl",
    "T-512": "variance_pnl",
    "T-534": "futures_pnl", "T-535": "futures_pnl",
    "T-436": "return", "T-320": "return",
    "T-53": "descriptive",      # change in the VIX index: not tradeable
    "T-515": "descriptive",     # ratio of variance levels: mean / sd is not an effect
}


def pool_check(keys, allow):
    """Raise unless every key has a class and every class is in `allow`."""
    bad = {k: UNIT_CLASS.get(k, "untyped") for k in keys if UNIT_CLASS.get(k) not in allow}
    if bad:
        raise ValueError("refusing to pool: " + ", ".join(f"{k} is {v}" for k, v in sorted(bad.items())))
    return True
