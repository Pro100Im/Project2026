#!/usr/bin/env python3
"""Tally the hand codes in manual_codes_*.json -> manual_code_counts.json (+ stdout).

For every code: number of reviews carrying it, share of the hand-coded set, split by the
reviewer's thumb, median playtime at review of the reviews carrying it, and a split by
period (patch dates taken from the Steam news feed, see news_*.json).

A review is counted once per code. Shares are shares of the hand-coded set named in the
header (all 164 Goblin Buster reviews; all 276 negative Outhold reviews; a seeded random
sample of 200 of the 1,893 positive Outhold reviews), NOT of all players.

  python -I -X utf8 count_manual_codes.py
"""
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent

# period boundaries (unix time of the Steam announcement of the patch)
GB_PATCH_1_1_31 = 1762477189      # 2025-11-07 00:59 UTC  "Endless Mode, Rebalancing, and Bug Fixes: Patch v1.1.31"
GB_HELLFIRE = 1790649685          # 2026-09-29 02:41 UTC  "Hellfire Depths is here!"
OH_V1_0_4 = 1766071472            # 2025-12-18 15:24 UTC  "Update v1.0.4 - Balance"
OH_V1_1_3 = 1773051209            # 2026-03-09 10:13 UTC  "Update v1.1.3 - Endless Mode + Artifact Levels"

SETS = [
    ("goblin_buster_all", "goblin_buster_reviews.json", "manual_codes_goblin_buster.json",
     [("before_v1.1.31 (2025-10-31..11-06)", None, GB_PATCH_1_1_31),
      ("v1.1.31_to_Hellfire (2025-11-07..2026-09-28)", GB_PATCH_1_1_31, GB_HELLFIRE),
      ("after_Hellfire (2026-09-29..)", GB_HELLFIRE, None)]),
    ("outhold_negative", "outhold_reviews.json", "manual_codes_outhold_negative.json",
     [("before_v1.0.4 (2025-12-12..12-18)", None, OH_V1_0_4),
      ("v1.0.4_to_v1.1.3 (2025-12-18..2026-03-09)", OH_V1_0_4, OH_V1_1_3),
      ("after_v1.1.3 (2026-03-09..)", OH_V1_1_3, None)]),
    ("outhold_positive_sample", "outhold_reviews.json", "manual_codes_outhold_positive_sample.json",
     [("before_v1.0.4 (2025-12-12..12-18)", None, OH_V1_0_4),
      ("v1.0.4_to_v1.1.3 (2025-12-18..2026-03-09)", OH_V1_0_4, OH_V1_1_3),
      ("after_v1.1.3 (2026-03-09..)", OH_V1_1_3, None)]),
]

# composite groups: a review counts once if it carries any of the codes
GROUPS = {
    "ANY length complaint (SHORT-)": ["SHORT-"],
    "ANY length mention (SHORT-, SHORTOK, WISH_MORE, CONTENT+)": ["SHORT-", "SHORTOK", "WISH_MORE", "CONTENT+"],
    "ANY too-hard / blocked (WALL-, HPSCALE-, CAP-)": ["WALL-", "HPSCALE-", "CAP-"],
    "ANY too-easy (EASY-)": ["EASY-"],
    "ANY grind / repetition / forced loss (GRIND-, REPET-, FORCEDLOSS-)": ["GRIND-", "REPET-", "FORCEDLOSS-"],
    "ANY one-right-answer (PUZZLE-, CHALL-, RESPEC-)": ["PUZZLE-", "CHALL-", "RESPEC-"],
    "ANY dominance / balance complaint (DOM-, BAL-)": ["DOM-", "BAL-"],
    "ANY dominance mention (DOM-, DOM+, BAL-)": ["DOM-", "DOM+", "BAL-"],
    "ANY no-strategy / too simple (NOSTRAT-, SIMPLE-)": ["NOSTRAT-", "SIMPLE-"],
    "ANY economy / idle complaint (ECON-, IDLE-)": ["ECON-", "IDLE-"],
    "ANY technical (BUG-, SAVE-)": ["BUG-", "SAVE-"],
    "ANY price complaint (PRICE-)": ["PRICE-"],
    "ANY price praise (PRICE+)": ["PRICE+"],
    "ANY build / tree / strategy praise (BUILD+, TREE+, STRAT+, RESPEC+)": ["BUILD+", "TREE+", "STRAT+", "RESPEC+"],
    "NO codable content (GENERIC+, GENERIC-)": ["GENERIC+", "GENERIC-"],
}


def median(vals):
    vals = sorted(vals)
    if not vals:
        return None
    n = len(vals)
    return round((vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2), 2)


def tally(label, reviews_file, codes_file, periods):
    revs = json.loads((DATA_DIR / reviews_file).read_text(encoding="utf-8"))
    mc = json.loads((DATA_DIR / codes_file).read_text(encoding="utf-8"))
    coded = {int(k): set(v) for k, v in mc["codes"].items()}
    n = len(coded)
    n_pos = sum(1 for i in coded if revs[i]["voted_up"])
    n_neg = n - n_pos
    per_n = {}
    for name, lo, hi in periods:
        per_n[name] = sum(1 for i in coded if (lo is None or revs[i]["timestamp_created"] >= lo)
                          and (hi is None or revs[i]["timestamp_created"] < hi))

    def row(idx):
        idx = sorted(idx)
        pos = sum(1 for i in idx if revs[i]["voted_up"])
        r = {"n": len(idx), "share_of_coded_pct": round(100 * len(idx) / n, 1),
             "in_positive_reviews": pos, "in_negative_reviews": len(idx) - pos,
             "share_of_positive_pct": round(100 * pos / n_pos, 1) if n_pos else None,
             "share_of_negative_pct": round(100 * (len(idx) - pos) / n_neg, 1) if n_neg else None,
             "median_playtime_at_review_h": median([revs[i]["playtime_at_review_min"] / 60 for i in idx]),
             "by_period": {}}
        for name, lo, hi in periods:
            k = sum(1 for i in idx if (lo is None or revs[i]["timestamp_created"] >= lo)
                    and (hi is None or revs[i]["timestamp_created"] < hi))
            r["by_period"][name] = {"n": k, "share_of_period_pct": round(100 * k / per_n[name], 1) if per_n[name] else None}
        return r

    all_codes = sorted({c for cs in coded.values() for c in cs})
    by_code = {c: row([i for i, cs in coded.items() if c in cs]) for c in all_codes}
    by_code = dict(sorted(by_code.items(), key=lambda kv: -kv[1]["n"]))
    groups = {}
    for g, cs in GROUPS.items():
        idx = [i for i, c in coded.items() if c & set(cs)]
        if idx:
            groups[g] = row(idx)
    return {"n_hand_coded": n, "n_positive": n_pos, "n_negative": n_neg, "n_by_period": per_n,
            "code_assignments": sum(len(v) for v in coded.values()),
            "median_playtime_at_review_h_all_coded": median([revs[i]["playtime_at_review_min"] / 60 for i in coded]),
            "by_code": by_code, "groups": groups}


def main():
    out = {"_method": __doc__.strip()}
    for label, rf, cf, periods in SETS:
        if not (DATA_DIR / cf).exists():
            continue
        t = tally(label, rf, cf, periods)
        out[label] = t
        print(f"\n=== {label}: n={t['n_hand_coded']} (pos {t['n_positive']}, neg {t['n_negative']}), "
              f"{t['code_assignments']} code assignments, median playtime {t['median_playtime_at_review_h_all_coded']} h")
        print("    periods:", t["n_by_period"])
        pn = list(t["n_by_period"])
        print(f"{'code':70s} {'n':>4s} {'%':>6s} {'pos':>4s} {'neg':>4s} {'%pos':>6s} {'%neg':>6s} {'med h':>6s}   " + " | ".join(p.split(' ')[0][:22] for p in pn))
        for section in ("by_code", "groups"):
            for c, r in t[section].items():
                per = " | ".join(f"{r['by_period'][p]['n']:3d} ({str(r['by_period'][p]['share_of_period_pct']):>5s}%)" for p in pn)
                print(f"{c:70s} {r['n']:4d} {r['share_of_coded_pct']:6.1f} {r['in_positive_reviews']:4d} {r['in_negative_reviews']:4d} "
                      f"{str(r['share_of_positive_pct']):>6s} {str(r['share_of_negative_pct']):>6s} {str(r['median_playtime_at_review_h']):>6s}   {per}")
            print("    ---")
    (DATA_DIR / "manual_code_counts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
