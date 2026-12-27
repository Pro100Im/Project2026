#!/usr/bin/env python3
"""Download every public Steam user review of Outhold and Goblin Buster.

Endpoint (found in the Steam store front-end bundle, December 2026):
    https://store.steampowered.com/ajaxappreviews/<appid>?filter=recent&cursor=*...
The older documented endpoint /appreviews/<appid>?json=1 answered "302 -> store home"
on the retrieval date, so the front-end endpoint is used instead. It returns the same
JSON shape (query_summary, cursor, reviews[]).

What is written (all paths are relative to the data/ directory that contains scripts/):
    raw_pages/<game>_page_NNN.json   every page as returned, with reviewer identity removed
    <game>_reviews.json              one JSON array of reduced review objects
    review_query_summaries.json      query_summary blocks for several filter combinations
    review_histograms.json           /appreviewhistogram/<appid> answers (reviews per period)

Reviewer names, Steam ids, avatars, profile URLs and recommendation ids are never written.

Run:  python -I -X utf8 fetch_reviews.py
"""
import json
import subprocess
import sys
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = DATA_DIR / "raw_pages"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

GAMES = {
    "outhold": 3767740,
    "goblin_buster": 2482250,
}

BASE_PARAMS = {
    "filter": "recent",              # newest first; the cursor then walks the whole list
    "date_range_type": "all",
    "day_range": "30",
    "start_date": "-1",
    "end_date": "-1",
    "filter_offtopic_activity": "0",  # do not hide "off-topic" periods
    "playtime_filter_max": "0",
    "playtime_filter_min": "0",
    "playtime_type": "all",
    "purchase_type": "all",          # Steam purchases and key activations
    "review_type": "all",            # positive and negative
    "hardware_os": "all",
    "hardware_cpu": "all",
    "hardware_gpu": "all",
    "hardware_device_type": "all",
    "use_review_quality": "0",       # do not apply the store's "review quality" filter
    "language": "all",
    "num_per_page": "100",
    "origin": "https://store.steampowered.com",
}


def http_get_json(url: str, referer: str, tries: int = 5):
    """GET through curl (a plain urllib call is not needed; curl is what was verified)."""
    last_err = None
    for attempt in range(tries):
        proc = subprocess.run(
            ["curl", "-sS", "-L", "--compressed", "--max-time", "60",
             "-A", UA, "-H", "Accept: application/json", "-H", f"Referer: {referer}", url],
            capture_output=True,
        )
        body = proc.stdout.decode("utf-8", errors="replace")
        try:
            data = json.loads(body)
            if isinstance(data, dict):
                return data
            last_err = f"unexpected JSON type {type(data)}"
        except json.JSONDecodeError as exc:
            last_err = f"not JSON ({exc}); first bytes: {body[:120]!r}; stderr: {proc.stderr[:200]!r}"
        time.sleep(3 + attempt * 4)
    raise RuntimeError(f"GET failed for {url}: {last_err}")


def reviews_url(appid: int, cursor: str, **overrides) -> str:
    params = dict(BASE_PARAMS)
    params.update(overrides)
    params["cursor"] = cursor
    return f"https://store.steampowered.com/ajaxappreviews/{appid}?" + urllib.parse.urlencode(params)


def strip_identity(review: dict) -> dict:
    """Copy of a raw review without anything that identifies the reviewer."""
    clean = {k: v for k, v in review.items() if k != "recommendationid"}
    author = review.get("author") or {}
    clean["author"] = {
        k: author.get(k)
        for k in ("playtime_forever", "playtime_last_two_weeks", "playtime_at_review",
                  "deck_playtime_at_review", "last_played")
        if k in author
    }
    return clean


def reduce_review(review: dict) -> dict:
    author = review.get("author") or {}
    return {
        "voted_up": bool(review.get("voted_up")),
        "language": review.get("language"),
        "playtime_at_review_min": author.get("playtime_at_review"),
        "playtime_forever_min": author.get("playtime_forever"),
        "timestamp_created": review.get("timestamp_created"),
        "timestamp_updated": review.get("timestamp_updated"),
        "review": review.get("review", ""),
        "developer_response": review.get("developer_response"),
        "timestamp_dev_responded": review.get("timestamp_dev_responded"),
        "votes_up": review.get("votes_up"),
        "votes_funny": review.get("votes_funny"),
        "weighted_vote_score": review.get("weighted_vote_score"),
        "comment_count": review.get("comment_count"),
        "steam_purchase": review.get("steam_purchase"),
        "received_for_free": review.get("received_for_free"),
        "refunded": review.get("refunded"),
        "written_during_early_access": review.get("written_during_early_access"),
        "primarily_steam_deck": review.get("primarily_steam_deck"),
    }


def fetch_all(game: str, appid: int) -> dict:
    referer = f"https://store.steampowered.com/app/{appid}/"
    seen_ids = set()
    reduced = []
    cursor = "*"
    seen_cursors = set()
    page_no = 0
    first_summary = None
    while True:
        if cursor in seen_cursors:
            print(f"[{game}] cursor repeated, stopping")
            break
        seen_cursors.add(cursor)
        data = http_get_json(reviews_url(appid, cursor), referer)
        if data.get("success") != 1:
            raise RuntimeError(f"[{game}] success != 1: {str(data)[:300]}")
        reviews = data.get("reviews") or []
        if page_no == 0:
            first_summary = data.get("query_summary")
        if not reviews:
            print(f"[{game}] empty page, stopping")
            break
        page_no += 1
        new = 0
        for r in reviews:
            rid = r.get("recommendationid")
            if rid in seen_ids:
                continue
            seen_ids.add(rid)
            reduced.append(reduce_review(r))
            new += 1
        raw_page = {
            "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "request": {"appid": appid, "page": page_no, "params_without_cursor": BASE_PARAMS},
            "query_summary": data.get("query_summary"),
            "cAppRecommendationCount": data.get("cAppRecommendationCount"),
            "rgPlaytimePresetHours": data.get("rgPlaytimePresetHours"),
            "rgReviewTags": data.get("rgReviewTags"),
            "reviews": [strip_identity(r) for r in reviews],
        }
        (RAW_DIR / f"{game}_page_{page_no:03d}.json").write_text(
            json.dumps(raw_page, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[{game}] page {page_no}: {len(reviews)} reviews, {new} new, total {len(reduced)}")
        cursor = data.get("cursor")
        if not cursor:
            print(f"[{game}] no cursor, stopping")
            break
        time.sleep(1.2)
    reduced.sort(key=lambda r: r["timestamp_created"] or 0)
    (DATA_DIR / f"{game}_reviews.json").write_text(
        json.dumps(reduced, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"pages": page_no, "reviews": len(reduced), "first_page_query_summary": first_summary}


def fetch_summaries(appid: int) -> dict:
    """query_summary for several filter combinations (first page only, one review each)."""
    referer = f"https://store.steampowered.com/app/{appid}/"
    combos = {
        "all_languages__all_purchases": {},
        "all_languages__steam_purchases": {"purchase_type": "steam"},
        "all_languages__non_steam_purchases": {"purchase_type": "non_steam_purchase"},
        "english__all_purchases": {"language": "english"},
        "english__steam_purchases": {"language": "english", "purchase_type": "steam"},
        "russian__all_purchases": {"language": "russian"},
        "russian__steam_purchases": {"language": "russian", "purchase_type": "steam"},
        "schinese__all_purchases": {"language": "schinese"},
        "all_languages__all_purchases__review_quality_filter_on": {"use_review_quality": "1"},
        "all_languages__all_purchases__offtopic_filter_on": {"filter_offtopic_activity": "1"},
    }
    out = {}
    for name, overrides in combos.items():
        url = reviews_url(appid, "*", num_per_page="1", **overrides)
        data = http_get_json(url, referer)
        out[name] = {
            "overrides": overrides,
            "query_summary": data.get("query_summary"),
            "cAppRecommendationCount": data.get("cAppRecommendationCount"),
        }
        time.sleep(1.0)
    return out


def fetch_histogram(appid: int) -> dict:
    url = f"https://store.steampowered.com/appreviewhistogram/{appid}?l=english"
    return http_get_json(url, f"https://store.steampowered.com/app/{appid}/")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    fetch_log = {"started_utc": started, "endpoint": "https://store.steampowered.com/ajaxappreviews/<appid>",
                 "base_params": BASE_PARAMS, "games": {}}
    summaries = {"retrieved_utc": started}
    histograms = {"retrieved_utc": started}
    for game, appid in GAMES.items():
        fetch_log["games"][game] = {"appid": appid, **fetch_all(game, appid)}
        summaries[game] = fetch_summaries(appid)
        histograms[game] = fetch_histogram(appid)
    fetch_log["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (DATA_DIR / "review_fetch_log.json").write_text(json.dumps(fetch_log, ensure_ascii=False, indent=1), encoding="utf-8")
    (DATA_DIR / "review_query_summaries.json").write_text(json.dumps(summaries, ensure_ascii=False, indent=1), encoding="utf-8")
    (DATA_DIR / "review_histograms.json").write_text(json.dumps(histograms, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(fetch_log["games"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
