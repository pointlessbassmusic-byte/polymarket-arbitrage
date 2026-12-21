import json
import registry as R


def test_chain_and_tamper(tmp_path):
    log = tmp_path / "r.jsonl"
    (tmp_path / "p.md").write_text("# T\nclaim\n")
    R.append("prereg", "X-1", {"doc": "p.md", "prior": 0.1}, log, tmp_path)
    R.append("verdict", "X-1", {"verdict": "FAIL", "result": "none"}, log, tmp_path)
    assert R.verify(log, tmp_path) == []
    (tmp_path / "p.md").write_text("# T\nclaim, edited after the fact\n")
    assert any("changed after registration" in b for b in R.verify(log, tmp_path))
    (tmp_path / "p.md").write_text("# T\nclaim\n")
    rows = [json.loads(x) for x in log.read_text().splitlines()]
    rows[1]["verdict"] = "PASS"
    log.write_text("\n".join(json.dumps(r, sort_keys=True) for r in rows) + "\n")
    assert any("edited" in b for b in R.verify(log, tmp_path))


def test_no_verdict_without_prereg_and_no_reregister(tmp_path):
    import pytest
    log = tmp_path / "r.jsonl"
    (tmp_path / "p.md").write_text("# T\n")
    with pytest.raises(SystemExit):
        R.append("verdict", "X-9", {"verdict": "PASS", "result": ""}, log, tmp_path)
    R.append("prereg", "X-9", {"doc": "p.md"}, log, tmp_path)
    with pytest.raises(SystemExit):
        R.append("prereg", "X-9", {"doc": "p.md"}, log, tmp_path)
