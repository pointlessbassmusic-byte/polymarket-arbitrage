# Hosted recorders

A forward record kept inside a cloud session dies with that session. `install.sh` runs one recorder module on the
Linode as a sandboxed, keyless service so the record survives.

## Contract for a recorder module

- One module, started as `python -m <module>` from the repository root at a pinned commit, that runs until stopped.
  It is restarted 60 seconds after a crash, so it must resume from its own files.
- Public, keyless reads only. It is given no credential and must not look for one. No order route of any kind.
- It writes only under `$MANDEL_REC_STATE`. Everything else on the box is read-only or hidden.
- Dependencies: the standard library, `httpx` and `tzdata`. Anything it needs from another repository is copied into
  its own package (pure code only), with the source commit named in a comment.
- It keeps `summary.json` (under 200 kB, valid JSON) in its state directory: counts, the registered statistic so
  far, the last write time, and gaps. That file alone is pushed nightly to branch `rec/<name>`. Raw rows stay on the
  box: the repository is public and venue data may be licensed.
- It is polite: one process, bounded request rate, long backoff on 429 or 5xx, and it leaves a refusing source alone.
- 300 MB of memory and half a core. Rotate or compress its own files; the box's disk is shared.
- A gap is recorded, never filled in. A restart writes a `gap` entry with the missing interval.
- It writes each start (time, and a hash of its own file) into `summary.json`, so a replaced version can be told
  from the one before it. It does not call git for this: the service has no use for the checkout's history.

## Review and install

1. The child pushes the module and tells Mandel the branch, commit and module path.
2. Mandel reads the module at that commit: no credential reads, no writes outside the state directory, no order
   route, bounded rate. Mandel records the review on the ledger.
3. Mandel gives the user one line with `NAME`, `BRANCH`, `PIN` and `MODULE`. The user runs it. Nobody else can.
4. A new version is a new review and a new `PIN`. Running the install line again with the new `PIN` checks the
   new commit out and restarts the service; without the restart the running process would keep the old code. The
   state directory is kept, so the module must read what its earlier version wrote. The restart time is printed
   and appears in the recorder's next summary.

The installer never runs code from the checkout as root. It confirms the module exists with a file test
(`<module path>.py` or `<module path>/__main__.py`), and the module first runs inside the sandboxed service.

## pmus-pools (T-973)

`mandel.recorders.pmus_pools` reads the Polymarket US daily up/down liquidity programs.

Request rate, which is a property of the code:

- One book read per tracked market per 30-second block, and at most 12 tracked markets, so at most 24 book reads a
  minute. With the eight markets listed on 2026-12-22 it is 16 a minute, about 23,000 a day.
- When more than 12 markets are listed, markets of assets already on the record are kept first, then the rest in
  slug order. `left_out` in the summary counts what was dropped.
- One listing read every ten minutes: 144 a day.
- A forced listing read when a tracked book is not open (the daily roll, a pause, a market that answers 404), at
  most one a minute and for at most 90 minutes after that asset's book was first seen closed. On an ordinary day
  this is the roll: about 75 reads between the 17:00 New York close and the 18:15 commodity open, at most 90 when
  no next window is listed. Each separate pause adds at most 90 more.
- A window that opens more than 90 minutes after the one before it closed (the Sunday commodity open) is found by
  the ten-minute listing read, so its first sample can be up to ten minutes late.
- A market that answers 404 or 410 is skipped and counted, and is asked again only when a later listing names it.
- A book read that fails any other way (a 5xx, a timeout, an unreadable answer) backs off that market alone: it is
  not asked again for 300 seconds after an error status and 120 seconds after a timeout, and the other markets go
  on. This only removes reads. `skipped` in the summary counts these (`failed`, `failed_by`) and the lost blocks
  leave a `read failed` entry in `gaps`. When every book read of a block fails, or the listing read fails, the
  whole source is left alone for the same 300 or 120 seconds.
- 401 and 403 stop every request for a day, 429 for 30 minutes, and those stand-downs survive a restart. To resume
  earlier after a refusal is lifted, stop the service, remove that entry from `gaps` in `state.json`, and start it.

What the summary holds:

- Each slug date is tagged `regular`, `holiday` (slug dates 2026-12-24 to 2027-01-01), `partial` (the window that
  was running when the recorder first started) or `in_progress` (the newest date of each asset). A date is full at
  2,304 blocks. Full dates, the mean share and the by-hour table are given for regular and holiday dates apart.
- `closed` counts blocks in which the book answered but was not open. The mean is given with those blocks dropped
  and with them scored zero. Expired books after a window's close are not counted.
- Per date, the mean share before and after New York midnight, because a window spans two New York days.
- Program parameters per asset and date, with a flag and both values when they changed inside a date.
- `code_epochs`: one entry per version of the module file, with the first and latest start and a start count.
- `gaps`: restarts that lost blocks, stand-downs, periods with a book not open, periods in which one market's
  reads failed, periods with no market tracked, a window that left the listing and came back, and blocks that ran
  long. Intervals can overlap.
- At most the newest 200 dates are listed, fewer when the file would pass 200 kB. Older dates stay in the
  per-class totals.

Raw rows keep every book level and stay on the box. They stop for good once the state directory holds 1 GB, with
one `gaps` entry; the cells continue. To resume them after clearing space, stop the service, remove `raw_stopped`
from `state.json`, and start it.
