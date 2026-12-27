#!/usr/bin/env python3
"""Download store metadata that the notes quote: appdetails, news/patch notes, review-summary
block embedded in the store page, current player count.

Sources:
    https://store.steampowered.com/api/appdetails?appids=<appid>&l=english&cc=us
    https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid=<appid>&count=200&maxlength=0
    https://store.steampowered.com/app/<appid>/?l=english      (data-props of the "appreviews" block)
    https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/?appid=<appid>

Writes (relative to the data/ directory that contains scripts/):
    appdetails_<game>.json, news_<game>.json, store_page_review_summary.json, current_players.json

Run:  python -I -X utf8 fetch_store_meta.py
"""
import html
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
GAMES = {"outhold": 3767740, "goblin_buster": 2482250}


def curl(url: str, cookies: str = "") -> str:
    cmd = ["curl", "-sS", "-L", "--compressed", "--max-time", "60", "-A", UA,
           "-H", "Accept-Language: en-US,en;q=0.9"]
    if cookies:
        cmd += ["-b", cookies]
    cmd.append(url)
    return subprocess.run(cmd, capture_output=True, check=True).stdout.decode("utf-8", errors="replace")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    summaries = {"retrieved_utc": now}
    players = {"retrieved_utc": now}
    for game, appid in GAMES.items():
        details = curl(f"https://store.steampowered.com/api/appdetails?appids={appid}&l=english&cc=us")
        (DATA_DIR / f"appdetails_{game}.json").write_text(details, encoding="utf-8")
        d = json.loads(details)[str(appid)]["data"]
        print(game, "| name:", d.get("name"), "| release:", d.get("release_date"),
              "| price:", (d.get("price_overview") or {}).get("final_formatted"),
              "| recommendations:", (d.get("recommendations") or {}).get("total"),
              "| achievements:", (d.get("achievements") or {}).get("total"))

        news = curl(f"https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid={appid}&count=200&maxlength=0")
        (DATA_DIR / f"news_{game}.json").write_text(news, encoding="utf-8")
        items = json.loads(news)["appnews"]["newsitems"]
        print(f"  news items: {len(items)}")
        for it in items:
            date = datetime.fromtimestamp(it["date"], timezone.utc).strftime("%Y-%m-%d")
            print(f"   {date} [{it.get('feedlabel')}] {it.get('title')}  ({len(it.get('contents') or '')} chars)")

        page = curl(f"https://store.steampowered.com/app/{appid}/?l=english",
                    cookies="birthtime=0; lastagecheckage=1-January-1990; wants_mature_content=1")
        m = re.search(r'data-featuretarget="appreviews"\s+data-props="([^"]*)"', page)
        props = json.loads(html.unescape(m.group(1))) if m else None
        tooltips = [html.unescape(t) for t in re.findall(r'data-tooltip-html="([^"]*user reviews[^"]*)"', page)]
        summaries[game] = {"store_url": f"https://store.steampowered.com/app/{appid}/",
                           "appreviews_props": props, "review_tooltips": sorted(set(tooltips))}
        print("  store page review block:", json.dumps(props)[:600] if props else None)
        print("  tooltips:", sorted(set(tooltips)))

        cur = curl(f"https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/?appid={appid}")
        players[game] = json.loads(cur).get("response")
        print("  current players:", players[game])
    (DATA_DIR / "store_page_review_summary.json").write_text(json.dumps(summaries, ensure_ascii=False, indent=1), encoding="utf-8")
    (DATA_DIR / "current_players.json").write_text(json.dumps(players, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
