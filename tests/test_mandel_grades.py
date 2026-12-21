from mandel.live.grades import feedback, grade_all, grade_row


def _r(**kw):
    base = {"id": "X", "owner": "Mandel", "mode": "paper", "state": "running", "status": "", "n_now": 5, "n_target": 60,
            "progress": 0.08, "verified": "Mandel records"}
    base.update(kw)
    return base


def test_rules_worst_first():
    assert grade_row(_r(), [])["grade"] == "A"
    assert grade_row(_r(sessions_undecided=3), [])["grade"] == "B"
    assert grade_row(_r(verified="child's own figures as of 2026-12-16"), [])["grade"] == "B"
    assert grade_row(_r(n_now=0, progress=0.0), [])["grade"] == "C"
    assert grade_row(_r(n_now=None, progress=None), [])["grade"] == "C"
    assert grade_row(_r(state="waiting", n_now=0), [])["grade"] == "D"
    assert grade_row(_r(progress=1.0, n_now=60), [])["grade"] == "D"                    # its read is due
    assert grade_row(_r(), [{"node": "X", "kind": "checkpoint", "message": "read due"}])["grade"] == "D"
    assert grade_row(_r(phase_failed=1), [])["grade"] == "D"
    assert grade_row(_r(status="killed: read on 2026-12-10 as registered"), [])["grade"] == "F"
    assert grade_row(_r(state="proposed", n_now=None), [])["grade"] == "-"


def test_feedback_links_arms_to_results_and_lists_attention():
    graded = grade_all([_r(id="T-9"), _r(id="T-8", state="waiting", n_now=0, mode="live")], [])
    assert [g["id"] for g in graded] == ["T-8", "T-9"]                                  # worst first
    conv = {"supported": 3, "converted": 1, "live": 1,
            "converted_rows": [{"id": "T-1", "slug": "a", "arms": ["T-8", "T-9"], "modes": ["live", "paper"]}],
            "backlog": [{"id": "T-2", "slug": "b", "kind": "underlying-strategy"}, {"id": "T-3", "slug": "c", "kind": "options-strategy"}]}
    fb = feedback(graded, conv)
    assert fb["lineage"][0]["weakest"] == "D" and [a["id"] for a in fb["attention"]] == ["T-8"]
    assert fb["backlog_underlying"] == ["T-2"] and fb["backlog_options"] == 1


def test_forward_stat_is_none_without_two_days():
    from mandel.live.grades import forward_stat
    assert forward_stat([]) is None


def test_quarter_end_shadow_counts_forward_days_only(tmp_path):
    import json

    from mandel.live import tracker as T
    rows = [{"kind": "close.decision", "day": "2026-11-27", "month_end_next": True},      # before the column starts
            {"kind": "close.decision", "day": "2026-12-30", "month_end_next": True},      # December: removed
            {"kind": "close.decision", "day": "2027-01-28", "month_end_next": True},      # January: kept
            {"kind": "close.decision", "day": "2027-01-29", "month_end_next": False}]
    (tmp_path / "wide-journal.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    p = T.linode_progress(tmp_path)["T-576"]
    assert p["n_now"] == 3 and p["shadow_signal_days"] == 2 and p["shadow_kept_ex_quarter_end"] == 1
