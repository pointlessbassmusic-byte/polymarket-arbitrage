"""Program 2 batch 10 scorer (batch10.md)."""
exec(open("batch09.py").read().split("# 9.1")[0])
rows = []
for rid, sym, y0 in (("10.1", "SLV", 2006), ("10.2", "TLT", 2003), ("10.3", "USO", 2006), ("10.4", "IBIT", 2024), ("10.5", "EFA", 2002)):
    m, t, n = tstat(list(on_minus_day(sym, y0).values()))
    rows.append({"id": rid, "idea": f"overnight minus intraday on {sym} (fresh asset for 9.5)", "stat": f"{m:+.2f} bp a day, t {t:+.2f}, {n} days", "p": p_from_t(t), "own_pass": t >= 2})
for r in rows:
    assert r["p"] == r["p"] and "nan" not in r["stat"], r
    print(r["id"], r["stat"], f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
a = record(10, rows)
print("program 2 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
