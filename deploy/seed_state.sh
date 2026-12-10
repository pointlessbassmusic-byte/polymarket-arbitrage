#!/usr/bin/env bash
# Seed a rebuilt box's state from the branch its nightly push writes. Run by each installer before any timer is enabled.
#
#   seed_state.sh paper   <state dir> <https repo> <ssh repo>     branch paper/journal   -> spread*.json, journal.jsonl
#   seed_state.sh live    <state dir> <https repo> <ssh repo>     branch live/journal    -> HALT, journal.jsonl
#   seed_state.sh capture <data dir>  <https repo> <ssh repo>     branch capture/status  -> capture/{shadow,daily,weekly}.jsonl,
#                                                                 capture/calibration*, capture/scores.json,
#                                                                 wide/spread*.json, wide/journal.jsonl
#
# Why: a fresh box has an empty state directory. Without this the runner starts a new journal, forgets the spread it
# holds and plans a second one, and the first nightly push is refused because its journal is shorter than the branch's.
# Rules:
#   * nothing local is ever overwritten (only an absent or empty file is filled in);
#   * the paper, live and widened state is restored as one set and only when the journal itself is absent, because a
#     spread.json or a missing HALT beside a journal that exists means something. The journal is what marks a set as
#     restored, so it is copied LAST and in one step: a seed that stops half way is done again by the next run. (It
#     used to go first, and an interrupted run left the journal without the spread state or the HALT; the re-run then
#     said "nothing restored".)
#   * the one thing checked beside an existing journal is the live arm's HALT: a box restored from a disk image older
#     than a halt has a journal and no HALT file, while the branch holds both. The HALT comes back whenever the branch
#     has one, the box has none and the box's journal is not longer than the branch's (a longer local journal means
#     the box has run since its last push, and a HALT missing there is one the user lifted). This only stops buys.
#   * when the branch cannot be read the script stops non-zero and the installer enables no timer. A first install
#     (the branch is not on origin) starts empty and says so.
# MANDEL_PUSH_CLONE overrides the clone directory (the same clone the push script uses).
set -euo pipefail
KIND=$1; ROOT=$2; REPO=$3; SSH_REPO=$4
# shellcheck source=deploy/journal_lib.sh
. "$(dirname "${BASH_SOURCE[0]}")/journal_lib.sh"

restore() {  # <the branch's file> <local path>: copy when the local file is absent or empty, else keep and say so
  local src=$1 dst=$2 name tmp
  name=$(basename "$dst")
  [ -f "$src" ] || return 0
  if [ -s "$dst" ]; then
    case $src in
      *.jsonl) if [ "$(mj_lines "$dst")" -lt "$(mj_lines "$src")" ]; then
                 echo "   WARNING: kept local $dst ($(mj_lines "$dst") lines); the branch's copy has $(mj_lines "$src"): the nightly push will refuse until the two are merged by hand"
               else echo "   kept local $name ($(mj_lines "$dst") lines)"; fi ;;
      *) echo "   kept local $name" ;;
    esac
    return 0
  fi
  mkdir -p "$(dirname "$dst")"
  tmp=$(dirname "$dst")/.seeding.$$                        # a dot name: the push scripts' *.json* globs never pick it up
  cp "$src" "$tmp"; mv "$tmp" "$dst"                       # in one step: a half-copied journal would read as "already seeded"
  case $src in *.jsonl) echo "   restored $name ($(mj_lines "$dst") lines)" ;; *) echo "   restored $name" ;; esac
}

fetch_branch() {  # leaves the clone at the branch tip, or exits: 0 when there is no such branch, 1 when it cannot be read
  local rc=0
  mj_remote "$REPO" "$SSH_REPO"
  mj_branch_on_remote "$MJ_REMOTE" "$BRANCH" || rc=$?
  if [ "$rc" = 1 ]; then echo "   branch $BRANCH is not on origin (a first install): ${1:-starting empty}"; exit 0; fi
  if [ "$rc" != 0 ]; then
    echo "cannot read branch $BRANCH on $MJ_REMOTE${2:-, and this box has no state}: stopping before any timer is enabled." >&2
    echo "${3:-Starting empty while the branch holds the record would fork it.} Fix the network or the deploy key and re-run." >&2
    exit 1
  fi
  mj_sync "$J" "$MJ_REMOTE" "$BRANCH"
  echo "   ${4:-restoring from} branch $BRANCH at $(git -C "$J" log -1 --format='%h, committed %cI' "refs/remotes/origin/$BRANCH")"
}

case $KIND in
  paper|live)
    BRANCH=$KIND/journal
    J=${MANDEL_PUSH_CLONE:-$HOME/mandel-$KIND-journal}
    if [ -s "$ROOT/journal.jsonl" ]; then
      nl=$(mj_lines "$ROOT/journal.jsonl")
      echo "   $ROOT/journal.jsonl has $nl lines: nothing restored"
      [ "$KIND" = live ] || exit 0
      # Real money: is this box's journal behind the branch, and does the branch hold a HALT this box lacks?
      fetch_branch "nothing to compare with" " to compare this box's journal and HALT with it" \
                   "A box restored from an older disk image could be missing a HALT the branch holds." "compared with"
      nb=$(mj_lines "$J/journal.jsonl")
      if [ "$nl" -lt "$nb" ]; then
        echo "   WARNING: kept local $ROOT/journal.jsonl ($nl lines); the branch's copy has $nb: the nightly push will refuse until the two are merged by hand"
      fi
      if [ -f "$J/HALT" ] && [ ! -e "$ROOT/HALT" ] && [ "$nl" -le "$nb" ]; then
        cp "$J/HALT" "$ROOT/HALT"
        echo "   HALT restored from the branch (this box had none and its journal is not ahead of the branch's): buys stay halted until you remove $ROOT/HALT"
      fi
      exit 0
    fi
    fetch_branch
    if [ "$KIND" = paper ]; then
      for f in "$J"/spread*.json; do restore "$f" "$ROOT/$(basename "$f")"; done
    else
      restore "$J/HALT" "$ROOT/HALT"
    fi
    restore "$J/journal.jsonl" "$ROOT/journal.jsonl"             # last: its presence is what says the set was restored
    if [ "$KIND" = paper ]; then
      if [ -f "$ROOT/spread.json" ]; then echo "   the open spread, per the restored spread.json: $(cat "$ROOT/spread.json")"
      else echo "   no spread.json on the branch: no spread is open"; fi
    elif [ -f "$ROOT/HALT" ]; then echo "   HALT restored: buys stay halted until you remove $ROOT/HALT"; fi
    ;;
  capture)
    BRANCH=capture/status
    J=${MANDEL_PUSH_CLONE:-$HOME/mandel-capture-push}
    C=$ROOT/capture; W=$ROOT/wide
    missing=0
    for f in "$C/shadow.jsonl" "$C/daily.jsonl" "$C/weekly.jsonl" "$C/calibration.jsonl" "$C/scores.json" "$W/journal.jsonl"; do
      [ -s "$f" ] || missing=1
    done
    if [ "$missing" = 0 ]; then echo "   $C and $W hold every record the branch carries: nothing restored"; exit 0; fi
    fetch_branch
    for f in "$J"/shadow.jsonl "$J"/calibration*.json* "$J"/daily.jsonl "$J"/weekly.jsonl "$J"/scores.json; do
      restore "$f" "$C/$(basename "$f")"
    done
    # The widened sleeves' state is one set, like the paper runner's: restored only with the journal, which goes last.
    if [ -s "$W/journal.jsonl" ]; then
      restore "$J/wide-journal.jsonl" "$W/journal.jsonl"          # prints 'kept', and warns when the branch has more
    elif [ -f "$J/wide-journal.jsonl" ]; then
      pushed=0
      for f in "$J"/wide-spread*.json; do
        if [ -f "$f" ]; then pushed=1; n=$(basename "$f"); restore "$f" "$W/${n#wide-}"; fi
      done
      if [ "$pushed" = 0 ]; then
        # A branch tip written before the push carried the spread state (every tip up to 2026-11-16): the state is
        # rebuilt from the journal's own record of each underlying's orders. A spread is open, per the journal, when
        # its OPENING ORDER FILLED ('order.fill', status filled) and no closing order of ours filled after it and no
        # row says it ended ('spread.gone', 'spread.closed'). Nothing else is evidence:
        #   * a 'spread.check' row is not. The first version of this rebuild took an underlying's last check row, and on
        #     the real journal that rebuilt GLD 335/330, whose opening order had been rejected on 2026-11-12 (the checks
        #     were written because the account was long the 335 put as a leg of the GLD 340/335 spread), and left out
        #     the two spreads really in the account: GLD 340/335 and USO 152/150, each set aside as 'closed' when a
        #     closing order was sent that then expired;
        #   * an opening order that was sent and has NO fill row (the box stopped before that evening's reconcile) is
        #     rebuilt too, and said so: the first options run asks the broker whether it filled.
        mkdir -p "$W"
        python3 - "$J/wide-journal.jsonl" "$W" <<'PY'
import json, os, re, sys

journal, out = sys.argv[1], sys.argv[2]
rows = []
for line in open(journal, encoding="utf-8", errors="replace"):
    try:
        r = json.loads(line)
    except ValueError:
        continue
    if isinstance(r, dict) and not r.get("dry_run"):
        rows.append(r)

ID = re.compile(r"w-([A-Z]{1,6})-(open|close)-(\d{4}-\d{2}-\d{2})")
ENDED_UNFILLED = ("expired", "canceled", "cancelled", "rejected")


def filled(r):
    try:
        return r.get("status") == "filled" or float(r.get("filled_qty") or 0) > 0
    except (TypeError, ValueError):
        return False


states, plans, legs, outcome, closes, ended, seen = {}, {}, {}, {}, {}, set(), []
for r in rows:
    kind, u, st = str(r.get("kind", "")), r.get("underlying"), r.get("state")
    if u and kind.startswith("spread.") and u not in seen and re.fullmatch(r"[A-Z]{1,6}", str(u)):
        seen.append(u)
    if u and isinstance(st, dict) and st.get("opened"):
        states[(u, str(st["opened"]))] = st                     # the state file's own content, as the box journaled it
        if kind in ("spread.gone", "spread.closed", "spread.unfilled"):
            ended.add((u, str(st["opened"])))                   # the runner already recorded how this one ended
    if kind == "spread.plan" and u and isinstance(r.get("plan"), dict):
        plans[(u, str(r.get("day")))] = r["plan"]
    order = r.get("order") if isinstance(r.get("order"), dict) else None
    m = ID.fullmatch(str((order or r).get("client_order_id") or ""))
    if not m:
        continue
    u2, verb, day = m.groups()
    if u2 not in seen:
        seen.append(u2)
    if kind == "order.sent" and verb == "open":
        try:
            short, long_ = order["legs"][0]["symbol"], order["legs"][1]["symbol"]
            legs[(u2, day)] = (short, long_, abs(float(order.get("limit_price"))))
        except (KeyError, IndexError, TypeError, ValueError):
            legs.setdefault((u2, day), None)
        outcome.setdefault((u2, day), "unknown")
    elif kind == "order.sent" and verb == "close":
        closes.setdefault(u2, []).append((day, order["client_order_id"], False))
    elif kind == "order.rejected" and verb == "open":
        outcome.setdefault((u2, day), "unfilled")
    elif kind == "order.fill" and verb == "open":
        if filled(r):
            outcome[(u2, day)] = "filled"
        elif str(r.get("status")) in ENDED_UNFILLED and outcome.get((u2, day)) != "filled":
            outcome[(u2, day)] = "unfilled"
    elif kind == "order.fill" and verb == "close" and filled(r):
        cid, lst = r.get("client_order_id"), closes.setdefault(u2, [])
        if any(c == cid for _, c, _ in lst):
            lst[:] = [(d, c, f or c == cid) for d, c, f in lst]
        else:
            lst.append((day, cid, True))


def state_for(u, day):
    st = states.get((u, day))
    if isinstance(st, dict) and all(st.get(k) for k in ("expiry", "short", "long", "opened")) and "credit" in st:
        return dict(st)
    plan, leg = plans.get((u, day)), legs.get((u, day))
    if isinstance(plan, dict) and plan.get("expiry") and leg:
        return {"expiry": str(plan["expiry"])[:10], "short": leg[0], "long": leg[1], "credit": plan.get("credit_mid", leg[2]), "opened": day}
    return None


for u in seen:
    path = os.path.join(out, f"spread-{u}.json")
    days = sorted(d for (uu, d) in outcome if uu == u)
    held = [d for d in days if outcome[(u, d)] == "filled" and (u, d) not in ended
            and not any(f and cd >= d for cd, _, f in closes.get(u, []))]
    unknown = [d for d in days if outcome[(u, d)] == "unknown" and (u, d) not in ended]
    pick, why = (held[0], "its opening order filled and no closing order has") if held else \
                (unknown[-1], "its opening order was sent and the journal has no fill row for it: the first options run asks the broker") if unknown else (None, "")
    st = state_for(u, pick) if pick else None
    if pick and st is None:
        print(f"   {u}: w-{u}-open-{pick} looks open ({why}) but the journal does not hold its legs and expiry: no state rebuilt; "
              f"check the account for an open {u} spread")
        continue
    if not pick:
        last = [r for r in rows if r.get("underlying") == u and str(r.get("kind", "")).startswith("spread.")][-1:]
        print(f"   {u}: no spread state rebuilt: no opening order of {u} is filled and unclosed in the journal"
              + (f" (its last spread row is {last[0].get('kind')} on {last[0].get('day')})" if last else "")
              + f"; check the account for an open {u} spread")
        continue
    sent = [c for d, c, _ in closes.get(u, []) if d >= pick]
    if sent and not st.get("closing"):
        st["closing"] = sent                                    # closing orders sent for it: the runner asks whether one filled
    if os.path.exists(path):
        print(f"   kept local spread-{u}.json")
    else:
        tmp = os.path.join(out, f".spread-{u}.json.tmp")        # a dot name: no push glob picks up a half-written file
        with open(tmp, "w") as f:
            f.write(json.dumps(st))
        os.replace(tmp, path)
        print(f"   rebuilt spread-{u}.json from the journal ({why}): {st['short']} / {st['long']}, opened {pick}, expiry {st['expiry']}"
              + (f", closing order(s) sent and not filled: {', '.join(sent)}" if sent else ""))
    others = [d for d in held[1:] + ([] if pick in unknown else unknown) if d != pick]
    if others:
        print(f"   WARNING {u}: the journal also leaves open the spread(s) opened {', '.join(others)}; one state file holds one spread: "
              f"check the account for a second open {u} spread")
PY
      fi
      restore "$J/wide-journal.jsonl" "$W/journal.jsonl"          # last: its presence is what says the set was restored
    fi
    ;;
  *) echo "usage: seed_state.sh paper|live|capture <dir> <https repo> <ssh repo>" >&2; exit 64 ;;
esac
