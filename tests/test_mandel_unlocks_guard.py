from mandel.archive import Archive
from mandel.data import unlocks
from mandel.data.store import Observation, ObservationStore
from mandel.ledger import Ledger


def _obs(n):
    return [Observation("t", "k", f"r{i}", observed_at=f"2020-01-{i + 1:02d}T00:00:00+00:00",
                        available_at=f"2020-01-{i + 1:02d}T00:00:00+00:00", value={"i": i}) for i in range(n)]


def _store(tmp_path):
    return ObservationStore(Archive(tmp_path / "archive", ledger=Ledger(tmp_path / "ledger.jsonl")))


def test_an_empty_answer_never_replaces_a_stored_history(tmp_path):
    s = _store(tmp_path)
    unlocks._write(s, "b", _obs(5), recipe="r")
    k = unlocks._write(s, "b", [], recipe="r")
    assert k.refused and s.archive.get("b").rows == 5 and "kept 5" in k.rows


def test_a_shorter_answer_keeps_the_stored_bundle_unless_allowed(tmp_path):
    s = _store(tmp_path)
    unlocks._write(s, "b", _obs(5), recipe="r")
    assert unlocks._write(s, "b", _obs(3), recipe="r").refused
    assert s.archive.get("b").rows == 5
    assert unlocks._write(s, "b", _obs(3), recipe="r", allow_shrink=True).rows == 3


def test_a_new_or_longer_bundle_is_written(tmp_path):
    s = _store(tmp_path)
    assert unlocks._write(s, "n", _obs(2), recipe="r").rows == 2
    assert unlocks._write(s, "n", _obs(4), recipe="r").rows == 4
    assert unlocks._write(s, "e", [], recipe="r").refused
