#!/usr/bin/env bash
# Shared by the three nightly push scripts (deploy/*/push_*.sh) and deploy/seed_state.sh. Sourced, never run.
#
# The files these scripts move are the forward tests' record, written before outcomes, and for weeks at a time the
# branch on GitHub is the only copy off the box. Two rules follow, and every function here serves one of them:
#   * a push never replaces the branch's history with a shorter or a different one (mj_guard_append_only, exit 2);
#   * local state is never overwritten from the branch: a restore only fills in what is absent (deploy/seed_state.sh).
# A box rebuilt from nothing starts with an empty state directory; before these rules the first nightly push from it
# would have failed non-fast-forward at best and, from a fresh clone, replaced months of journal with a few rows.

MJ_KEY=$HOME/.ssh/mandel_journal

# The remote to use, in MJ_REMOTE: SSH when the deploy key file exists, else HTTPS (which can read a public repository
# and cannot push). Git is told to use THAT key and nothing else, so a push does not depend on ~/.ssh/config, and
# never to prompt: these run from systemd, where a question is a hang.
mj_remote() {  # <https repo> <ssh repo>
  export GIT_TERMINAL_PROMPT=0
  if [ -f "$MJ_KEY" ]; then
    export GIT_SSH_COMMAND="${GIT_SSH_COMMAND:-ssh -i '$MJ_KEY' -o IdentitiesOnly=yes -o BatchMode=yes}"
    MJ_REMOTE=$2
  else
    MJ_REMOTE=$1
  fi
}

# Is the branch on the remote? 0 yes, 1 no, 2 cannot tell (network, authentication). 'git ls-remote --exit-code'
# exits 2 when no ref matches and something else when the remote cannot be read; "cannot tell" stays its own answer,
# because treating it as "no" would start an orphan branch over a record that exists.
mj_branch_on_remote() {  # <remote> <branch>
  local rc=0
  git ls-remote --exit-code --heads "$1" "refs/heads/$2" >/dev/null || rc=$?
  case $rc in 0) return 0 ;; 2) return 1 ;; *) return 2 ;; esac
}

# Bring the push clone to the branch tip: fetch and hard reset when the branch exists on origin (MJ_ON_ORIGIN=1), so a
# rebuilt box or a clone left behind by a failed push starts from what GitHub holds; an orphan branch with an empty
# tree when it does not (MJ_ON_ORIGIN=0, the first push). Returns non-zero, having copied nothing, when origin cannot
# be read. Refuses a directory that is not empty and not a clone: the reset below would be let loose on someone's files.
mj_sync() {  # <clone dir> <remote> <branch>
  local dir=$1 remote=$2 branch=$3 rc=0
  if [ ! -d "$dir/.git" ]; then
    if [ -e "$dir" ] && [ -n "$(ls -A "$dir" 2>/dev/null)" ]; then
      echo "refusing: $dir exists, is not empty and is not a git clone" >&2; return 1
    fi
    mkdir -p "$dir"; git -C "$dir" init -q
  fi
  if git -C "$dir" remote get-url origin >/dev/null 2>&1; then git -C "$dir" remote set-url origin "$remote"
  else git -C "$dir" remote add origin "$remote"; fi
  mj_branch_on_remote "$remote" "$branch" || rc=$?
  case $rc in
    0) git -C "$dir" fetch -q origin "+refs/heads/$branch:refs/remotes/origin/$branch"
       git -C "$dir" checkout -q -f -B "$branch" "refs/remotes/origin/$branch"
       MJ_ON_ORIGIN=1 ;;
    1) if git -C "$dir" show-ref --verify -q "refs/heads/$branch"; then
         git -C "$dir" checkout -q -f "$branch"            # commits from a push that never landed: keep building on them
       else
         git -C "$dir" checkout -q --orphan "$branch"; git -C "$dir" rm -rfq . 2>/dev/null || true
       fi
       MJ_ON_ORIGIN=0 ;;
    *) echo "cannot read branch $branch on $remote: nothing copied, nothing pushed" >&2; return 1 ;;
  esac
}

# Lines in a file; 0 when it is absent.
mj_lines() { if [ -f "$1" ]; then wc -l < "$1" | tr -d '[:space:]'; else echo 0; fi; }

# Refuse (exit 2, one line on stderr) to replace the branch's copy of an append-only file with a local one that has
# fewer lines, or that does not begin with the branch's bytes. Fewer lines means a box that was rebuilt and not seeded,
# or restored from an older image: never a reason to truncate the record. A local file that is longer but starts
# differently is the same box a few weeks later, and would replace the record just the same. Every writer of these
# files appends (mandel._io.append_line, open(..., "a")), so the branch's copy is always the head of the local one.
mj_guard_append_only() {  # <local file> <the branch's copy> <name for the message>
  local lf=$1 bf=$2 name=$3 nl nb
  [ -s "$bf" ] || return 0                                 # not on the branch yet, or empty there: nothing to protect
  nl=$(mj_lines "$lf"); nb=$(mj_lines "$bf")
  if [ "$nl" -lt "$nb" ]; then
    echo "refusing to push: local $name has $nl lines and the branch's copy has $nb (a rebuilt or restored box that was not seeded? mandel/OPERATIONS.md, 'When the box goes silent')" >&2
    exit 2
  fi
  if ! cmp -s -n "$(wc -c < "$bf" | tr -d '[:space:]')" "$bf" "$lf"; then
    echo "refusing to push: local $name ($nl lines) does not begin with the branch's $nb lines: two different histories, merge them by hand (mandel/OPERATIONS.md, 'When the box goes silent')" >&2
    exit 2
  fi
}

# Commit whatever changed in the clone and push it to the branch. Nothing changed and nothing unpushed is a quiet 0.
# A plain push, never forced: if the branch moved since mj_sync the push fails and tomorrow's run starts from the new tip.
mj_commit_push() {  # <clone dir> <branch> <author name> <message>
  local dir=$1 branch=$2
  git -C "$dir" add -A
  if ! git -C "$dir" diff --cached --quiet; then
    git -C "$dir" -c user.name="$3" -c user.email=mandel@localhost commit -qm "$4"
  fi
  git -C "$dir" rev-parse -q --verify HEAD >/dev/null || return 0          # nothing was ever committed: nothing to push
  if [ "${MJ_ON_ORIGIN:-0}" = 1 ] && [ "$(git -C "$dir" rev-parse HEAD)" = "$(git -C "$dir" rev-parse "refs/remotes/origin/$branch")" ]; then
    return 0
  fi
  git -C "$dir" push -q origin "HEAD:refs/heads/$branch"
}

# The same commit and push for a caller that names the files it copied in this run: only those are staged, so anything
# else lying in the clone (a file left there by hand, or by an older version of a script) is never committed.
mj_commit_push_names() {  # <clone dir> <branch> <author name> <message> <file name>...
  local dir=$1 branch=$2 author=$3 message=$4
  shift 4
  if [ "$#" -gt 0 ]; then git -C "$dir" add -- "$@"; fi
  if ! git -C "$dir" diff --cached --quiet; then
    git -C "$dir" -c user.name="$author" -c user.email=mandel@localhost commit -qm "$message"
  fi
  git -C "$dir" rev-parse -q --verify HEAD >/dev/null || return 0          # nothing was ever committed: nothing to push
  if [ "${MJ_ON_ORIGIN:-0}" = 1 ] && [ "$(git -C "$dir" rev-parse HEAD)" = "$(git -C "$dir" rev-parse "refs/remotes/origin/$branch")" ]; then
    return 0
  fi
  git -C "$dir" push -q origin "HEAD:refs/heads/$branch"
}
