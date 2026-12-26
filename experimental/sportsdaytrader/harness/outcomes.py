"""Settlement of every match in the real-time tick files, from the public market record. -> data/explore/outcomes.json"""
import json
import time
from concurrent.futures import ThreadPoolExecutor

from common import DATA
from live_paper import bbo


def slugs() -> list[str]:
    s = set()
    for p in ("rt", "paper"):
        for line in (DATA / p / "ticks.jsonl").open():
            i = line.find('"slug": "') + 9
            s.add(line[i:line.find('"', i)])
    return sorted(s)


def main() -> None:
    out = DATA / "explore" / "outcomes.json"
    have = json.loads(out.read_text()) if out.exists() else {}
    for line in (DATA / "tt_pre2" / "matches.jsonl").open():   # table tennis: already read by the SDT-020 recorder
        r = json.loads(line)
        if r.get("px") in (0.0, 1.0):
            have[r["slug"]] = r["px"]
    todo = [s for s in slugs() if s not in have]
    print(len(have), "known,", len(todo), "to read", flush=True)

    def one(s):
        time.sleep(0.4)
        try:
            return s, bbo(s)["settle"]
        except Exception as e:  # noqa: BLE001
            return s, repr(e)[:80]
    bad = 0
    with ThreadPoolExecutor(2) as ex:
        for s, v in ex.map(one, todo):
            if isinstance(v, (int, float)) and v in (0.0, 1.0):
                have[s] = v
            else:
                bad += 1
                if isinstance(v, str):
                    print(s, v)
                    if "429" in v:
                        break
            if len(have) % 25 == 0:
                out.write_text(json.dumps(have))
    out.write_text(json.dumps(have))
    print(len(have), "settled,", bad, "open, void or unread")


if __name__ == "__main__":
    main()
