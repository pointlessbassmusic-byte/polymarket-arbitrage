"""Slow credit and income funds and their fast leaders (batch03.md), before any price was fetched."""
GROUPS = {"muni": ("IEF", ["MUB", "TFI", "HYD", "VTEB", "ITM", "MLN"]), "loan": ("HYG", ["BKLN", "SRLN", "FTSL"]),
          "junk": ("SPY", ["HYG", "JNK", "SJNK", "HYS", "ANGL"]), "preferred": ("SPY", ["PFF", "PGX", "PGF", "PSK"]),
          "bdc_reit": ("SPY", ["BIZD", "REM", "MORT"]), "em_debt": ("SPY", ["EMB", "EMLC", "PCY", "VWOB"]), "convert": ("SPY", ["CWB", "ICVT"])}
SYMS = sorted({x for a, v in GROUPS.values() for x in [a] + v} | {"IEF", "SPY", "TLT", "LQD"})
