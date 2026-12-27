#!/usr/bin/env python3
"""Tally of hand_coding_levels_towers.json (levels named as walls, tower verdicts).

For every list of review indices the script prints the number of reviews, the
thumb split, the median playtime at review (hours) and the dates, so that each
figure in the notes can be traced back to review indices.

Usage:  python -I -X utf8 hand_tally_levels_towers.py   -> hand_tally_levels_towers.json
"""
from __future__ import annotations

import datetime
import json
import statistics
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent
GAMES = {"outhold": "outhold_reviews.json", "goblin_buster": "goblin_buster_reviews.json"}


def day(ts: int) -> str:
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%d")


def describe(revs, idxs):
    idxs = sorted(set(int(i) for i in idxs))
    hours = [revs[i]["playtime_at_review_min"] / 60 for i in idxs]
    return {
        "n": len(idxs),
        "positive": sum(1 for i in idxs if revs[i]["voted_up"]),
        "negative": sum(1 for i in idxs if not revs[i]["voted_up"]),
        "median_hours_at_review": round(statistics.median(hours), 2) if hours else None,
        "first_date": day(min(revs[i]["timestamp_created"] for i in idxs)) if idxs else None,
        "last_date": day(max(revs[i]["timestamp_created"] for i in idxs)) if idxs else None,
        "review_indices": idxs,
        "languages": sorted({revs[i]["language"] for i in idxs}),
    }


def main():
    hc = json.loads((DATA_DIR / "hand_coding_levels_towers.json").read_text(encoding="utf-8"))
    out = {}
    for game, fname in GAMES.items():
        revs = json.loads((DATA_DIR / fname).read_text(encoding="utf-8"))
        g = hc[game]
        res = {"n_reviews": len(revs), "levels": {}, "towers": {}}
        for key, val in g["levels"].items():
            if key in ("codebook", "notes"):
                continue
            if isinstance(val, list):
                res["levels"][key] = describe(revs, val)
            else:
                res["levels"][key] = {k: describe(revs, v) for k, v in val.items()}
                allidx = sorted({i for v in val.values() for i in v})
                res["levels"][key + "__any"] = describe(revs, allidx)
        verd = g["towers"]["verdicts"]
        towers = sorted({t for v in verd.values() for t in v})
        for t in towers:
            res["towers"][t] = {}
            for code in ("S", "W", "F", "forced"):
                idxs = [int(i) for i, v in verd.items() if v.get(t) == code]
                if idxs:
                    res["towers"][t][code] = describe(revs, idxs)
        res["towers"]["__reviews_with_S_or_W_verdict"] = describe(
            revs, [int(i) for i, v in verd.items() if any(c in ("S", "W") for c in v.values())])
        # how many towers does one review call strong?
        n_strong = {}
        for i, v in verd.items():
            k = sum(1 for c in v.values() if c == "S")
            if k:
                n_strong[k] = n_strong.get(k, 0) + 1
        res["towers"]["__reviews_by_number_of_towers_called_strong"] = dict(sorted(n_strong.items()))
        # pairs called strong together
        pairs = {}
        for i, v in verd.items():
            s = sorted(t for t, c in v.items() if c == "S")
            for a in range(len(s)):
                for b in range(a + 1, len(s)):
                    pairs[s[a] + " + " + s[b]] = pairs.get(s[a] + " + " + s[b], 0) + 1
        res["towers"]["__pairs_called_strong_in_the_same_review"] = dict(sorted(pairs.items(), key=lambda kv: -kv[1]))
        out[game] = res

        print(f"=== {game} (n={len(revs)})")
        for key, val in res["levels"].items():
            if "n" in val:
                print(f"  {key}: n={val['n']} (+{val['positive']}/-{val['negative']}) median {val['median_hours_at_review']} h  {val['review_indices']}")
            else:
                for k, d in val.items():
                    print(f"  {key} [{k}]: n={d['n']} (+{d['positive']}/-{d['negative']}) median {d['median_hours_at_review']} h  {d['review_indices']}")
        for t, codes in res["towers"].items():
            if t.startswith("__"):
                continue
            parts = [f"{c}={d['n']} (+{d['positive']}/-{d['negative']})" for c, d in codes.items()]
            print(f"  tower {t}: " + "; ".join(parts))
        d = res["towers"]["__reviews_with_S_or_W_verdict"]
        print(f"  reviews with an S or W tower verdict: {d['n']} ({100 * d['n'] / len(revs):.1f}% of all reviews), +{d['positive']}/-{d['negative']}")
        print("  number of towers called strong per review:", res["towers"]["__reviews_by_number_of_towers_called_strong"])
        print("  pairs called strong together:", res["towers"]["__pairs_called_strong_in_the_same_review"])
    (DATA_DIR / "hand_tally_levels_towers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written hand_tally_levels_towers.json")


if __name__ == "__main__":
    main()
