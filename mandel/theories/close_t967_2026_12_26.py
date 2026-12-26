"""Close T-967 from its one registered read, and mark T-1068 and T-1069 as running on paper. Run once."""
import json
from pathlib import Path

from mandel.ledger import Ledger

P = Path(__file__).with_name("registry.json")
if __name__ == "__main__":
    raw = json.loads(P.read_text())
    rows = {t["id"]: t for t in (raw if isinstance(raw, list) else raw["theories"])}
    assert rows["T-967"]["status"] == "untested"
    rows["T-967"].update(status="not_supported", results=["the one read at 150 live fills, 2026-12-26 (pointless-repo telemetry aae1a5f, t967_read.txt)"])
    for i in ("T-1068", "T-1069"):
        assert rows[i]["status"] == "blocked"
        rows[i].update(status="untested", blocked_on="", testable_now=True)
    P.write_text(json.dumps(raw, indent=1, ensure_ascii=False) + "\n")
    L = Ledger()
    print(L.append("child.report", {"child": "kelly", "tests": ["T-967"], "theories": ["T-967"], "verdict": "not supported", "source": "pointless-repo telemetry aae1a5f t967_read.txt, read on the server 2026-12-26T01:28:32Z by mandel/live/fill_read.py (sha256 0ce26522...dc1e)",
        "judged": {"fills": 150, "contracts": 779.9, "windows": 96, "markout60_per_contract_c": -2.761, "se_c": 1.381, "t": -2.0, "markout60_per_fill_c": -1.996, "t_per_fill": -1.57, "bar": "above zero with t >= 2 on both"},
        "settled": {"per_contract_c": 2.681, "t": 0.5, "per_order_c": 2.107, "t_per_order": 0.41, "usd": 20.91, "floor_ok": True},
        "reported": {"markout_5s_c": -1.128, "markout_300s_c": 1.159, "normal_size_per_fill_c": [-1.112, 107], "multiplied_size_per_fill_c": [-4.198, 43], "runs_3_4_5plus_settled_c": [2.653, -3.317, 10.241], "fill_share": 0.8824, "marks_missing": 0},
        "after_the_read": {"filled": 37, "arm_total_usd": 79.73, "note": "not scored"},
        "frozen": {"hash": "e1dd2a6ab44017e8dc35ab9ba78f71a1208a81f2a3aee55afcb968449af3a5af", "order_ids": "150, kept on the server because its reports are public"},
        "action": "The rule is parked. Mandel recommends that the run-of-three bets on every coin go to paper. The user decides."}, actor="mandel").seq)
    print(L.append("note.recorded", {"topic": "paper test of the Polymarket US coin rules has started", "theories": ["T-1068", "T-1069"], "source": "pointless-repo telemetry aae1a5f updown_paper.txt",
        "state": {"service_since": "2026-12-26T01:30:05Z", "connected": True, "windows": 0, "books": 2930, "trades": 2918, "trades_with_no_taker_side": 197},
        "fault": "a connection holds 10 subscriptions and the host asked for more; fixed in PR 192, read at 7b20f11 with no objection, waiting for the user"}, actor="mandel").seq)
