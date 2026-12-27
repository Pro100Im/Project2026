#!/usr/bin/env python3
"""Extra statistics used in the notes -> extra_stats.json (+ stdout).

1. Share of positive reviews by patch period (all fetched reviews of each game).
2. Outhold: the November 2026 review spike (daily counts, language mix, length, playtime).
3. Outhold: complaint codes weighted to all reviews
      estimate = (negative reviews with the code, census of 276)
               + (share of the code in the 200-review positive sample) x 1,893 positive reviews
   with a 95% Wilson interval for the positive-sample share.
4. Positive share by playtime-at-review bucket, both games.

  python -I -X utf8 extra_stats.py
"""
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent

GB_PATCH_1_1_31 = 1762477189   # 2025-11-07 00:59 UTC
GB_HELLFIRE = 1790649685       # 2026-09-29 02:41 UTC
OH_V1_0_2 = 1765828839         # 2025-12-15 20:00 UTC  v1.0.2 Endgame Balance
OH_V1_0_4 = 1766071472         # 2025-12-18 15:24 UTC  v1.0.4 Balance
OH_V1_1_3 = 1773051209         # 2026-03-09 10:13 UTC  v1.1.3 Endless Mode + Artifact Levels


def load(name):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def pct(a, b):
    return round(100 * a / b, 1) if b else None


def quantile(vals, q):
    vals = sorted(vals)
    if not vals:
        return None
    pos = (len(vals) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(vals) - 1)
    return round(vals[lo] + (vals[hi] - vals[lo]) * (pos - lo), 2)


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def by_period(revs, bounds):
    out = {}
    for name, lo, hi in bounds:
        sel = [r for r in revs if (lo is None or r["timestamp_created"] >= lo) and (hi is None or r["timestamp_created"] < hi)]
        pos = sum(1 for r in sel if r["voted_up"])
        out[name] = {"n": len(sel), "positive": pos, "negative": len(sel) - pos, "positive_pct": pct(pos, len(sel)),
                     "median_playtime_at_review_h": quantile([r["playtime_at_review_min"] / 60 for r in sel], .5)}
    return out


def main():
    out = {"_method": __doc__.strip()}
    oh = load("outhold_reviews.json")
    gb = load("goblin_buster_reviews.json")

    out["positive_share_by_period"] = {
        "goblin_buster": by_period(gb, [("before_v1.1.31 (2025-10-31..11-06)", None, GB_PATCH_1_1_31),
                                        ("v1.1.31_to_Hellfire (2025-11-07..2026-09-28)", GB_PATCH_1_1_31, GB_HELLFIRE),
                                        ("after_Hellfire (2026-09-29..)", GB_HELLFIRE, None)]),
        "outhold": by_period(oh, [("before_v1.0.2 (2025-12-12..12-15)", None, OH_V1_0_2),
                                  ("v1.0.2_to_v1.0.4 (2025-12-15..12-18)", OH_V1_0_2, OH_V1_0_4),
                                  ("v1.0.4_to_v1.1.3 (2025-12-18..2026-03-09)", OH_V1_0_4, OH_V1_1_3),
                                  ("after_v1.1.3 (2026-03-09..)", OH_V1_1_3, None)]),
    }

    # --- Outhold November 2026 spike
    def month(r):
        return datetime.fromtimestamp(r["timestamp_created"], tz=timezone.utc).strftime("%Y-%m")

    def day(r):
        return datetime.fromtimestamp(r["timestamp_created"], tz=timezone.utc).strftime("%Y-%m-%d")

    nov = [r for r in oh if month(r) == "2026-11"]
    rest = [r for r in oh if month(r) != "2026-11"]

    def describe(sel):
        return {"n": len(sel), "positive_pct": pct(sum(1 for r in sel if r["voted_up"]), len(sel)),
                "median_chars": quantile([len(r["review"]) for r in sel], .5),
                "share_under_50_chars_pct": pct(sum(1 for r in sel if len(r["review"]) < 50), len(sel)),
                "median_playtime_at_review_h": quantile([r["playtime_at_review_min"] / 60 for r in sel], .5),
                "share_received_for_free_pct": pct(sum(1 for r in sel if r.get("received_for_free")), len(sel)),
                "share_steam_purchase_pct": pct(sum(1 for r in sel if r.get("steam_purchase")), len(sel)),
                "top_languages": Counter(r["language"] for r in sel).most_common(6)}

    days = Counter(day(r) for r in nov)
    out["outhold_november_2026_spike"] = {
        "november_2026": describe(nov), "all_other_months": describe(rest),
        "reviews_per_day_nov_2026": dict(sorted(days.items())),
        "days_with_10_or_more_reviews": {d: n for d, n in sorted(days.items()) if n >= 10},
    }

    # --- weighted complaint estimates for Outhold
    neg_codes = load("manual_codes_outhold_negative.json")["codes"]
    pos_codes = load("manual_codes_outhold_positive_sample.json")["codes"]
    n_pos_total = sum(1 for r in oh if r["voted_up"])
    n_all = len(oh)
    n_sample = len(pos_codes)
    codes = ["SHORT-", "GRIND-", "CHALL-", "REPET-", "PRICE-", "PUZZLE-", "TREE-", "BUG-", "CAP-", "WALL-", "FORCEDLOSS-",
             "NOSTRAT-", "SLOW-", "DOM-", "BAL-", "NOTINCR-", "MAP-", "EASY-", "QOL-", "RESPEC-", "END-", "HPSCALE-"]
    est = {}
    for c in codes:
        k_neg = sum(1 for v in neg_codes.values() if c in v)
        k_pos = sum(1 for v in pos_codes.values() if c in v)
        lo, hi = wilson(k_pos, n_sample)
        point = k_neg + k_pos / n_sample * n_pos_total
        est[c] = {"negative_reviews_with_code": k_neg, "positive_sample_with_code": k_pos,
                  "positive_sample_share_pct": pct(k_pos, n_sample),
                  "estimated_reviews_all": round(point), "estimated_share_of_all_reviews_pct": round(100 * point / n_all, 1),
                  "interval_95_share_of_all_reviews_pct": [round(100 * (k_neg + lo * n_pos_total) / n_all, 1),
                                                           round(100 * (k_neg + hi * n_pos_total) / n_all, 1)]}
    out["outhold_complaints_weighted_to_all_reviews"] = {"n_all": n_all, "n_positive": n_pos_total, "n_negative": n_all - n_pos_total,
                                                         "n_positive_sample": n_sample, "codes": est}

    # --- positive share by playtime bucket
    def buckets(revs):
        edges = [(0, 1), (1, 2), (2, 3), (3, 5), (5, 8), (8, 12), (12, 20), (20, 1e9)]
        res = {}
        for lo, hi in edges:
            sel = [r for r in revs if lo <= r["playtime_at_review_min"] / 60 < hi]
            res[f"{lo}-{hi if hi < 1e9 else 'inf'}h"] = {"n": len(sel), "share_of_reviews_pct": pct(len(sel), len(revs)),
                                                         "positive_pct": pct(sum(1 for r in sel if r["voted_up"]), len(sel))}
        return res

    out["positive_share_by_playtime_bucket"] = {"outhold": buckets(oh), "goblin_buster": buckets(gb)}

    (DATA_DIR / "extra_stats.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
