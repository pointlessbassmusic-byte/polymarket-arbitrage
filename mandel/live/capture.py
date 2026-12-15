"""
Linode data captures: Mandel's daily and weekly fetches, run where they can run every day, with the raw data kept there.
=======================================================================================================================

    python -m mandel.live.capture daily     # after the US close: Deribit books, index and rate histories, social
                                            # (Cboe delayed chains and Reddit RSS are closed sources: not requested)
    python -m mandel.live.capture weekly    # Sunday: the slower histories (Yahoo OHLC, factors, FOMC, Deribit, VX, AQR)
    python -m mandel.live.capture score     # forward-test statistics that need the raw chains (T-542's parity share)
    python -m mandel.live.capture status    # a data-free summary: newest day and count per bundle family

Run with MANDEL_ARCHIVE_ROOT and MANDEL_DATA_ROOT pointing outside the checkout (deploy/capture/install.sh sets both),
so the pinned checkout never changes. Raw chains are Cboe's delayed data and stay on the box (in_git=False). Only
``status.json`` and ``scores.json`` (names, dates, counts and statistics; no rows) are pushed, to branch
capture/status, for Mandel to read. Every step runs even if an earlier one fails; failures are recorded in status.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from mandel.paths import DATA_ROOT

DAILY = [["options-fetch"], ["options-fetch", "--smile"], ["options-fetch", "--history"], ["social-fetch"],
         ["book-snapshot"]]
WEEKLY = [["unlock-fetch", "all"],
          ["-c", "from mandel.archive import Archive; from mandel.data.cboe_strategy import fetch_cboe_strategy as f; "
                 "f(Archive(), symbols=['PUT', 'BXM'])"]]       # the PUT index for T-565's forward read
OUT = Path(os.environ.get("MANDEL_CAPTURE_OUT") or (DATA_ROOT / "capture"))
_DATED = re.compile(r"^(?P<family>.+?)-(?P<day>\d{4}-\d{2}-\d{2})$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# A `-c` step is run as  python -c <this wrapper> <the step's code> <the step's other args>. The step's code is never
# joined to other source: it is compiled on its own, so a leading `from __future__ import`, a module docstring and its
# line numbers are what plain `python -c` gives. The wrapper puts THIS checkout first on sys.path (for `python -c` the
# current directory comes before PYTHONPATH, and a directory holding another `mandel` package would be imported
# instead), starts the notes, removes the code from sys.argv and its own two names from the module, and runs the code
# in the real `__main__` module (sys.modules["__main__"], with its __loader__ and __annotations__: pickle,
# multiprocessing and typing look names up there). An uncaught exception, KeyboardInterrupt included, goes to the
# interpreter as it does without the wrapper (same exit status, same sys.excepthook), with the wrapper's own frames
# taken off the traceback (from Python 3.13 a traceback quotes source lines: the step's code is registered for them,
# where linecache allows it).
_DASH_C = """import sys
sys.path.insert(0, {root!r})
def _run():
    import sys
    try:
        from mandel.data import fetchlog
        fetchlog.install()
    except Exception:
        pass
    g = sys.modules["__main__"].__dict__
    g.pop("_run", None)
    g.pop("sys", None)
    try:
        s = sys.argv.pop(1)
        c = compile(s, "<string>", "exec", 0, True)
        try:
            import linecache
            linecache._register_code(c, s, "<string>")
        except Exception:
            pass
        exec(c, g)
    except SystemExit:
        raise
    except BaseException as e:
        tb = e.__traceback__.tb_next
        hook = sys.excepthook
        def trimmed(t, v, _tb):
            sys.excepthook = hook
            hook(t, v.with_traceback(tb), tb)
        sys.excepthook = trimmed
        raise
_run()
"""


def step_command(args: list) -> list:
    """The argv a step runs with. `-m mandel` steps are unchanged; a `-c` step goes through _DASH_C."""
    if args[0] == "-c":
        root = str(Path(__file__).resolve().parents[2])       # the directory that holds this `mandel` package
        return [sys.executable, "-c", _DASH_C.format(root=root), args[1], *args[2:]]
    return [sys.executable, "-m", "mandel", *args]


_URL = re.compile(r"\b([A-Za-z][A-Za-z0-9+.-]*)://(?:[^/\s'\"@]*@)?([^/\s'\":?#@]*)[^\s'\"]*")
_PATH = re.compile(r"(?<![\w.:/~<-])~?/(?=[^/\s'\":])(?:[^/\s'\":]+/)*([^/\s'\":]*)")


def public_line(line: str) -> str:
    """A line of a step's output as the pushed row carries it: a URL becomes scheme://host (no user, path or query: a
    key can sit in any of them) and an absolute or home-relative path its last component (no directory or user name).
    A failing step's last lines are a traceback, an exception message quoting a file, or an httpx error quoting the
    whole URL."""
    return _PATH.sub(lambda m: m.group(1), _URL.sub(lambda m: f"{m.group(1)}://{m.group(2)}", line))


def _hold_histories() -> dict:
    """Before a step: a hard link (a copy where linking fails) to every stored UNDATED data bundle that has rows, so
    the step cannot destroy it (a bundle is replaced by rename, never written in place: the link keeps the old one). {name: (entry, bundle path, held path)}."""
    import shutil
    from mandel.archive import Archive
    a = Archive()
    keep = a.root / f".keep-{os.getpid()}"
    held = {}
    for e in a.entries():
        src = a._abs(e.path)
        if e.kind != "data" or e.rows <= 0 or _DATED.match(e.name) or not src.is_file():
            continue
        keep.mkdir(parents=True, exist_ok=True)
        dst = keep / f"{e.kind}-{src.name}"
        dst.unlink(missing_ok=True)
        try:
            os.link(src, dst)
        except OSError:
            shutil.copy2(src, dst)
        held[e.name] = (e, src, dst)
    return held


def _restore_emptied(held: dict) -> list:
    """After a step: a history that had rows and was re-stored with none gets its bundle and INDEX entry back. The
    weekly fetchers (mandel.data.unlocks) store whatever they were given, so a Sunday on which a host refuses would
    otherwise replace years of stored history with an empty bundle, rc 0: an empty answer never replaces a stored
    history. Returns the names put back; the ledger records each."""
    import shutil
    from mandel._io import file_lock
    from mandel.archive import Archive
    kept = []
    try:
        if held:
            a = Archive()
            for name, (old, src, dst) in held.items():
                now = a._entries.get(name)
                if now is None or now.rows != 0 or now.sha256 == old.sha256:
                    continue
                with file_lock(a.index_path):
                    os.replace(dst, src)
                    a._reload_index()
                    a._entries[name] = old
                    a._flush()
                kept.append(name)
                try:
                    a.ledger.append("archive.kept", {"name": name, "rows": old.rows, "sha256": old.sha256,
                                                     "reason": "re-stored with no rows by a capture step; the stored bundle was put back"}, actor="capture")
                except Exception:          # noqa: BLE001 - the bundle is back either way; the run row names it
                    pass
    finally:
        for d in {dst.parent for _, _, dst in held.values()}:
            shutil.rmtree(d, ignore_errors=True)
    return kept


def run_steps(steps: list, log_name: str) -> list:
    """Run each step in its own process and append one row for the run. A collector that is refused returns no rows and
    its step still ends rc 0, so each step's row also carries ``http_failures``: every answer with a status of 400 or
    more and every transport error it saw, counted by host, each with ``also_ok`` (the same host also answered below
    400 in that step); None, with ``http_log_error``, when that is not known (mandel.data.fetchlog). The row carries
    ``refused``, the hosts that answered this client 401, 403, 404 or 451 and gave no successful answer in that step,
    and ``refused_unknown``, the steps whose notes are not known: an empty ``refused`` means "nothing refused" only
    when ``refused_unknown`` is empty too. Until 2026-12-15 the rows of 2026-12-10 and 12-11, when Cboe answered 403
    and Reddit 404, read as clean runs. Each step's row also carries ``kept``: the stored undated histories the step
    re-stored with no rows, which were put back (``_restore_emptied``); None, with ``keep_error``, when that guard
    itself failed. ``tail`` is the step's last three output lines with URLs and paths cut down (``public_line``):
    the row is pushed to a public branch."""
    from mandel.data import fetchlog
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    for i, args in enumerate(steps):
        t0 = time.time()
        log = OUT / f".fetchlog-{os.getpid()}-{i}.jsonl"
        cmd = step_command(args)
        try:
            log.unlink(missing_ok=True)
        except OSError:
            pass
        keep = {}
        try:
            held = _hold_histories()
        except Exception as e:             # noqa: BLE001 - the guard never stops a capture; the row says it did not run
            held, keep = None, {"kept": None, "keep_error": type(e).__name__}
        p = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, fetchlog.ENV: str(log)})
        tail = [public_line(x) for x in (p.stdout + p.stderr).strip().splitlines()[-3:]]
        if held is not None:
            try:
                keep = {"kept": _restore_emptied(held)}
            except Exception as e:         # noqa: BLE001
                keep = {"kept": None, "keep_error": type(e).__name__}
        results.append({"step": " ".join(args)[:120], "rc": p.returncode, "seconds": round(time.time() - t0, 1), "tail": tail,
                        **fetchlog.read(log), **keep})
        try:
            log.unlink(missing_ok=True)
        except OSError:
            pass
        print(f"{' '.join(args)}: rc {p.returncode} in {time.time() - t0:.0f}s")
    row = {"ts": _now(), "steps": results, "refused": fetchlog.refused(results), "refused_unknown": fetchlog.refused_unknown(results)}
    if log_name == "daily.jsonl":
        row["sources_closed"] = sources_closed()   # every step can end rc 0 with a source closed: the row says which, and why
    with open(OUT / log_name, "a") as f:
        f.write(json.dumps(row) + "\n")
    return results


def sources_closed() -> dict:
    """{source: reason} for the daily sources this box does not request, by design (mandel.data.options.chain_sources,
    mandel.data.social.social_sources). Written into every daily run row and pushed with it."""
    from mandel.data.options import CBOE_CHAINS_CLOSED, chain_sources
    from mandel.data.social import REDDIT_CLOSED, social_sources
    out = {}
    if "cboe" not in chain_sources():
        out["cboe-delayed-chains"] = CBOE_CHAINS_CLOSED
    if "reddit" not in social_sources():
        out["reddit-rss"] = REDDIT_CLOSED
    return out


def status() -> dict:
    """Newest day and count per dated bundle family, created_at of undated bundles, plus the last run's step results."""
    from mandel.archive import Archive
    entries = {e.name: {"bytes": e.bytes, "created_at": e.created_at} for e in Archive().entries()}
    fams: dict = {}
    undated: dict = {}
    for name, e in entries.items():
        m = _DATED.match(name)
        if m:
            f = fams.setdefault(m.group("family"), {"latest": "", "count": 0, "bytes": 0})
            f["latest"] = max(f["latest"], m.group("day")); f["count"] += 1; f["bytes"] += int(e.get("bytes") or 0)
        else:
            undated[name] = str(e.get("created_at", ""))[:19]
    last = {}
    for log in ("daily.jsonl", "weekly.jsonl"):
        p = OUT / log
        if p.exists():
            lines = p.read_text().splitlines()
            if lines:
                last[log.split(".")[0]] = json.loads(lines[-1])
    st = {"as_of": _now(), "families": fams, "undated": undated, "last_runs": last}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "status.json").write_text(json.dumps(st, indent=1))
    return st


# T-542's two capture days before the box existed: their raw chains live only where they were fetched, and their
# parity shares are fixed in T-542's registration, so the box scores its own days and carries these two as recorded.
PRE_BOX_PARITY = {"2026-10-14": 0.022, "2026-10-15": 0.005}
PRE_BOX_DAYS = tuple(PRE_BOX_PARITY)


def score() -> dict:
    """T-542's per-day parity share on every capture day this box holds (T-505's parity_v2), written to scores.json.
    The two capture days before the box existed (2026-10-14: 2.2%, 2026-10-15: 0.5%) are in T-542's registration."""
    from mandel.archive import Archive
    from mandel.experiments import options_market as om
    from mandel.experiments.run import _chain_captures
    a = Archive()
    out = {"as_of": _now()}
    try:
        rep = om.parity_v2(_chain_captures(a, "SPX", exclude_days=PRE_BOX_DAYS), a.load("fred-DTB3"))
        out["T-542"] = {k: rep.get(k) for k in ("n_days", "verdict", "reason", "per_day", "days")} | {
            "pre_box_days": PRE_BOX_PARITY,
            "note": ("parity_v2 (T-505's construction) on this box's captures; T-542 counts days below 2% among the first 20, "
                     "the two pre-box days included at their registered values")}
    except Exception as e:                                       # recorded, not raised: the other scores still run
        out["T-542"] = {"error": f"{type(e).__name__}: {e}"[:400]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "scores.json").write_text(json.dumps(out, indent=1, default=str))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m mandel.live.capture")
    ap.add_argument("what", choices=["daily", "weekly", "score", "status"])
    a = ap.parse_args(argv)
    if a.what == "daily":
        run_steps(DAILY, "daily.jsonl"); status()
    elif a.what == "weekly":
        run_steps(WEEKLY, "weekly.jsonl"); status()
    elif a.what == "score":
        print(json.dumps(score(), default=str)[:2000])
    else:
        st = status()
        print(json.dumps({k: v for k, v in st["families"].items()}, indent=1)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
