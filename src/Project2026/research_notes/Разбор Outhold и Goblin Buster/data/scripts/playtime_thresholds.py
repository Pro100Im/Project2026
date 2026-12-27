#!/usr/bin/env python3
"""Extra playtime figures per game -> playtime_thresholds.json

* share of reviewers with playtime at review / total playtime ("forever", as of
  the fetch) at or above 1, 2, 3, 4, 5, 7, 10, 15, 20 hours;
* quantiles (p10, p25, p50, p75, p90, p95; linear interpolation) and the four
  buckets (<2 h, 2-5 h, 5-10 h, >=10 h) of total playtime;
* median total playtime of positive and of negative reviewers;
* playtime of reviewers whose review carries Steam's "refunded" flag.

Usage:  python -I -X utf8 playtime_thresholds.py
"""
from __future__ import annotations

import json
import statistics
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent
GAMES = {"outhold": "outhold_reviews.json", "goblin_buster": "goblin_buster_reviews.json"}


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    f = int(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def main():
    out = {}
    for g, fname in GAMES.items():
        r = json.loads((DATA_DIR / fname).read_text(encoding="utf-8"))
        at = [x["playtime_at_review_min"] / 60 for x in r]
        fo = [x["playtime_forever_min"] / 60 for x in r]
        n = len(r)
        res = {"n": n}
        for thr in (1, 2, 3, 4, 5, 7, 10, 15, 20):
            res[f"at_review_ge_{thr}h_pct"] = round(100 * sum(1 for v in at if v >= thr) / n, 1)
            res[f"forever_ge_{thr}h_pct"] = round(100 * sum(1 for v in fo if v >= thr) / n, 1)
        res["forever_p10_p25_p50_p75_p90_p95"] = [round(pct(fo, q), 2) for q in (0.1, 0.25, 0.5, 0.75, 0.9, 0.95)]
        res["forever_buckets_pct"] = {
            "<2h": round(100 * sum(1 for v in fo if v < 2) / n, 1),
            "2-5h": round(100 * sum(1 for v in fo if 2 <= v < 5) / n, 1),
            "5-10h": round(100 * sum(1 for v in fo if 5 <= v < 10) / n, 1),
            ">=10h": round(100 * sum(1 for v in fo if v >= 10) / n, 1)}
        neg = [x for x in r if not x["voted_up"]]
        pos = [x for x in r if x["voted_up"]]
        res["negative_n"] = len(neg)
        res["negative_forever_median_h"] = round(statistics.median([x["playtime_forever_min"] / 60 for x in neg]), 2)
        res["positive_forever_median_h"] = round(statistics.median([x["playtime_forever_min"] / 60 for x in pos]), 2)
        res["negative_at_review_under_2h_n"] = sum(1 for x in neg if x["playtime_at_review_min"] < 120)
        ref = [x for x in r if x.get("refunded")]
        res["refunded_n"] = len(ref)
        res["refunded_positive_n"] = sum(1 for x in ref if x["voted_up"])
        res["refunded_median_h_at_review"] = round(statistics.median([x["playtime_at_review_min"] / 60 for x in ref]), 2) if ref else None
        lens = [len(x.get("review") or "") for x in r]
        res["review_length_median_chars"] = statistics.median(lens)
        res["review_length_under_50_chars_pct"] = round(100 * sum(1 for v in lens if v < 50) / n, 1)
        res["developer_responses_n"] = sum(1 for x in r if x.get("developer_response"))
        out[g] = res
        print(g, json.dumps(res, ensure_ascii=False))
    (DATA_DIR / "playtime_thresholds.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written playtime_thresholds.json")


if __name__ == "__main__":
    main()
