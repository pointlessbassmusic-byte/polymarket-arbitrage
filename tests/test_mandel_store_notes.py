"""A free-form ledger row of kind insight.recorded with no id is a note, not an insight record: reconcile must not
report it as an insight missing from the file (it made `mandel verify` exit 1 from 2026-10-26)."""

from mandel.ledger import Ledger
from mandel.store import InsightStore


def test_reconcile_ignores_idless_insight_rows(tmp_path):
    led = Ledger(tmp_path / "ledger.jsonl")
    store = InsightStore(tmp_path / "insights.jsonl", ledger=led)
    ins = store.add("a real insight", kind="fact", provenance=["user"], confidence=0.5)
    led.append("insight.recorded", {"day": "2026-10-26", "insight": "a free-form note, no id"}, actor="mandel")
    assert store.reconcile() == []
    assert ins.id in {i.id for i in store.all()}
