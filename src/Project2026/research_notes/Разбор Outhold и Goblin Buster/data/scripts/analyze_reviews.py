#!/usr/bin/env python3
"""Recompute every review statistic quoted in player_reception_pacing.md.

Input  (data/): outhold_reviews.json, goblin_buster_reviews.json, review_fetch_log.json
Output (data/): review_stats.json  (+ the same numbers printed as text)

Definitions
    positive share   = voted_up reviews / all reviews in the group
    playtime         = author.playtime_at_review (minutes) -> hours; reviews without the field are
                       left out of playtime statistics and counted in "n_missing"
    percentile       = linear interpolation between closest ranks (numpy default, "type 7")
    buckets          = [0,2) h, [2,5) h, [5,10) h, >=10 h
    "last 30 days"   = timestamp_created within 30*86400 s before the fetch start time
    "launch window"  = first 30 days after the earliest review in the file

Run:  python -I -X utf8 analyze_reviews.py
"""
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent
GAMES = ("outhold", "goblin_buster")
BUCKETS = (("<2h", 0, 2), ("2-5h", 2, 5), ("5-10h", 5, 10), (">=10h", 10, float("inf")))
FINE_BUCKETS = (("<0.5h", 0, 0.5), ("0.5-1h", 0.5, 1), ("1-2h", 1, 2), ("2-3h", 2, 3), ("3-4h", 3, 4),
                ("4-5h", 4, 5), ("5-6h", 5, 6), ("6-8h", 6, 8), ("8-10h", 8, 10), ("10-15h", 10, 15),
                ("15-20h", 15, 20), ("20-30h", 20, 30), (">=30h", 30, float("inf")))


def percentile(sorted_values, p):
    if not sorted_values:
        return None
    k = (len(sorted_values) - 1) * p / 100.0
    lo = int(k)
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (k - lo)


def describe_hours(minutes_list):
    hours = sorted(m / 60.0 for m in minutes_list)
    n = len(hours)
    if n == 0:
        return {"n": 0}
    out = {
        "n": n,
        "min": round(hours[0], 2),
        "p10": round(percentile(hours, 10), 2),
        "p25": round(percentile(hours, 25), 2),
        "median": round(percentile(hours, 50), 2),
        "p75": round(percentile(hours, 75), 2),
        "p90": round(percentile(hours, 90), 2),
        "p95": round(percentile(hours, 95), 2),
        "max": round(hours[-1], 2),
        "mean": round(sum(hours) / n, 2),
        "buckets": {},
        "fine_buckets": {},
    }
    for name, lo, hi in BUCKETS:
        c = sum(1 for h in hours if lo <= h < hi)
        out["buckets"][name] = {"count": c, "share_pct": round(100.0 * c / n, 1)}
    for name, lo, hi in FINE_BUCKETS:
        c = sum(1 for h in hours if lo <= h < hi)
        out["fine_buckets"][name] = {"count": c, "share_pct": round(100.0 * c / n, 1)}
    return out


def pos_neg(reviews):
    n = len(reviews)
    pos = sum(1 for r in reviews if r["voted_up"])
    return {"total": n, "positive": pos, "negative": n - pos,
            "positive_pct": round(100.0 * pos / n, 1) if n else None}


def playtime_block(reviews, field):
    have = [r for r in reviews if isinstance(r.get(field), (int, float))]
    block = {
        "field": field,
        "n_missing": len(reviews) - len(have),
        "all": describe_hours([r[field] for r in have]),
        "positive": describe_hours([r[field] for r in have if r["voted_up"]]),
        "negative": describe_hours([r[field] for r in have if not r["voted_up"]]),
        "positive_pct_by_bucket": {},
    }
    for name, lo, hi in BUCKETS:
        grp = [r for r in have if lo <= r[field] / 60.0 < hi]
        block["positive_pct_by_bucket"][name] = pos_neg(grp)
    return block


def analyze(game, reviews, fetch_ts):
    stats = {"n_reviews_in_file": len(reviews)}
    stats["overall"] = pos_neg(reviews)
    stats["steam_purchase_only"] = pos_neg([r for r in reviews if r.get("steam_purchase")])
    stats["non_steam_purchase"] = pos_neg([r for r in reviews if not r.get("steam_purchase")])
    stats["received_for_free"] = pos_neg([r for r in reviews if r.get("received_for_free")])
    stats["refunded_flag"] = pos_neg([r for r in reviews if r.get("refunded")])
    stats["primarily_steam_deck"] = pos_neg([r for r in reviews if r.get("primarily_steam_deck")])

    by_lang = defaultdict(list)
    for r in reviews:
        by_lang[r.get("language") or "unknown"].append(r)
    stats["by_language"] = {
        lang: {**pos_neg(rs), "share_of_all_pct": round(100.0 * len(rs) / len(reviews), 1)}
        for lang, rs in sorted(by_lang.items(), key=lambda kv: -len(kv[1]))
    }

    ts = [r["timestamp_created"] for r in reviews if r.get("timestamp_created")]
    first_ts, last_ts = min(ts), max(ts)
    stats["first_review_utc"] = datetime.fromtimestamp(first_ts, timezone.utc).isoformat(timespec="seconds")
    stats["last_review_utc"] = datetime.fromtimestamp(last_ts, timezone.utc).isoformat(timespec="seconds")
    recent = [r for r in reviews if r["timestamp_created"] >= fetch_ts - 30 * 86400]
    last90 = [r for r in reviews if r["timestamp_created"] >= fetch_ts - 90 * 86400]
    launch = [r for r in reviews if r["timestamp_created"] < first_ts + 30 * 86400]
    after_launch = [r for r in reviews if r["timestamp_created"] >= first_ts + 30 * 86400]
    stats["last_30_days"] = pos_neg(recent)
    stats["last_90_days"] = pos_neg(last90)
    stats["first_30_days_after_first_review"] = pos_neg(launch)
    stats["after_first_30_days"] = pos_neg(after_launch)

    by_month = defaultdict(list)
    for r in reviews:
        by_month[datetime.fromtimestamp(r["timestamp_created"], timezone.utc).strftime("%Y-%m")].append(r)
    stats["by_month"] = {m: pos_neg(rs) for m, rs in sorted(by_month.items())}

    stats["playtime_at_review"] = playtime_block(reviews, "playtime_at_review_min")
    stats["playtime_forever"] = playtime_block(reviews, "playtime_forever_min")
    # reviews at least 30 days old: playtime_forever is close to the reviewer's final total
    settled = [r for r in reviews if r["timestamp_created"] < fetch_ts - 30 * 86400]
    stats["playtime_forever_reviews_older_than_30_days"] = playtime_block(settled, "playtime_forever_min")
    # how much reviewers kept playing after writing the review
    both = [r for r in settled
            if isinstance(r.get("playtime_at_review_min"), (int, float))
            and isinstance(r.get("playtime_forever_min"), (int, float))]
    extra = sorted((r["playtime_forever_min"] - r["playtime_at_review_min"]) / 60.0 for r in both)
    stats["hours_played_after_review__reviews_older_than_30_days"] = {
        "n": len(extra),
        "share_with_more_than_0.5h_after_review_pct": round(100.0 * sum(1 for e in extra if e > 0.5) / len(extra), 1) if extra else None,
        "median": round(percentile(extra, 50), 2) if extra else None,
        "p75": round(percentile(extra, 75), 2) if extra else None,
        "p90": round(percentile(extra, 90), 2) if extra else None,
    }
    by_lang_play = {}
    for lang in ("english", "russian", "schinese"):
        by_lang_play[lang] = describe_hours(
            [r["playtime_at_review_min"] for r in by_lang.get(lang, [])
             if isinstance(r.get("playtime_at_review_min"), (int, float))])
    stats["playtime_at_review_by_language"] = by_lang_play

    lengths = sorted(len(r.get("review") or "") for r in reviews)
    stats["review_length_chars"] = {
        "median": percentile(lengths, 50), "p75": percentile(lengths, 75), "p90": percentile(lengths, 90),
        "share_under_50_chars_pct": round(100.0 * sum(1 for x in lengths if x < 50) / len(lengths), 1),
        "share_200_chars_or_more_pct": round(100.0 * sum(1 for x in lengths if x >= 200) / len(lengths), 1),
        "count_200_chars_or_more": sum(1 for x in lengths if x >= 200),
    }
    dev = [r for r in reviews if r.get("developer_response")]
    stats["developer_responses"] = {
        "count": len(dev),
        "on_negative": sum(1 for r in dev if not r["voted_up"]),
        "on_positive": sum(1 for r in dev if r["voted_up"]),
        "negative_reviews_total": stats["overall"]["negative"],
        "share_of_negative_reviews_answered_pct":
            round(100.0 * sum(1 for r in dev if not r["voted_up"]) / max(1, stats["overall"]["negative"]), 1),
    }
    return stats


def fmt_desc(d):
    if not d or not d.get("n"):
        return "n=0"
    b = d["buckets"]
    return (f"n={d['n']} p10={d['p10']} p25={d['p25']} med={d['median']} p75={d['p75']} p90={d['p90']} "
            f"p95={d['p95']} max={d['max']} mean={d['mean']} | "
            + " ".join(f"{k}:{v['count']} ({v['share_pct']}%)" for k, v in b.items()))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    log = json.loads((DATA_DIR / "review_fetch_log.json").read_text(encoding="utf-8"))
    fetch_ts = datetime.fromisoformat(log["started_utc"]).timestamp()
    result = {"fetch_started_utc": log["started_utc"], "games": {}}
    for game in GAMES:
        reviews = json.loads((DATA_DIR / f"{game}_reviews.json").read_text(encoding="utf-8"))
        s = analyze(game, reviews, fetch_ts)
        result["games"][game] = s
        print(f"\n================ {game} ================")
        for key in ("overall", "steam_purchase_only", "non_steam_purchase", "received_for_free", "refunded_flag",
                    "primarily_steam_deck", "last_30_days", "last_90_days",
                    "first_30_days_after_first_review", "after_first_30_days"):
            print(f"{key:36s} {s[key]}")
        print("first/last review:", s["first_review_utc"], s["last_review_utc"])
        print("-- by language")
        for lang, v in s["by_language"].items():
            print(f"   {lang:12s} {v}")
        print("-- by month")
        for m, v in s["by_month"].items():
            print(f"   {m} {v}")
        for block in ("playtime_at_review", "playtime_forever", "playtime_forever_reviews_older_than_30_days"):
            b = s[block]
            print(f"-- {block} (missing {b['n_missing']})")
            for grp in ("all", "positive", "negative"):
                print(f"   {grp:9s} {fmt_desc(b[grp])}")
            print("   fine buckets (all):", {k: f"{v['count']} ({v['share_pct']}%)" for k, v in b["all"]["fine_buckets"].items()})
            print("   positive % by bucket:", {k: f"{v['positive']}/{v['total']} = {v['positive_pct']}%" for k, v in b["positive_pct_by_bucket"].items()})
        print("-- hours after review:", s["hours_played_after_review__reviews_older_than_30_days"])
        print("-- playtime at review by language")
        for lang, d in s["playtime_at_review_by_language"].items():
            print(f"   {lang:9s} {fmt_desc(d)}")
        print("-- review length:", s["review_length_chars"])
        print("-- developer responses:", s["developer_responses"])
    (DATA_DIR / "review_stats.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
