import numpy as np

from mandel.data import binance_second_days as B


def test_round_trip_fills_absent_seconds_with_the_last_close():
    t0 = 1735689600
    rows = [(0, 100.5), (1, 100.51), (4, 99.0001)]
    csv = "\n".join(f"{(t0 + s) * 1000000},1,1,1,{p},0" for s, p in rows).encode()
    p, gone = B.parse(csv, "2025-01-01")
    c, g = B.unpack(B.pack("X", "2025-01-01", p, gone)["value"])
    assert np.allclose(c[:6], [100.5, 100.51, 100.51, 100.51, 99.0001, 99.0001]) and len(c) == 86400
    assert g[:6].tolist() == [False, False, True, True, False, True]
    assert np.array_equal(B.parse(csv.replace(b"000000,1,", b"000,1,"), "2025-01-01")[0], p)


def test_months():
    assert B.months("2025-11", "2026-02") == ["2025-11", "2025-12", "2026-01", "2026-02"]
