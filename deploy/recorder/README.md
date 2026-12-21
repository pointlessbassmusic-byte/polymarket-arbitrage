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

## Review and install

1. The child pushes the module and tells Mandel the branch, commit and module path.
2. Mandel reads the module at that commit: no credential reads, no writes outside the state directory, no order
   route, bounded rate. Mandel records the review on the ledger.
3. Mandel gives the user one line with `NAME`, `BRANCH`, `PIN` and `MODULE`. The user runs it. Nobody else can.
4. A new version is a new review and a new `PIN`.
