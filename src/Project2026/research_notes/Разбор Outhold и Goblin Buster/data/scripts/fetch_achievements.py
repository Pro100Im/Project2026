#!/usr/bin/env python3
"""Download achievement schemas (display name, description) and global unlock percentages.

Sources:
    https://api.steampowered.com/ISteamUserStats/GetGlobalAchievementPercentagesForApp/v2/?gameid=<appid>
    https://steamcommunity.com/stats/<appid>/achievements?l=english   (names and descriptions are in
        the JSON that the page embeds for its front-end; no key is needed)

Writes (relative to the data/ directory that contains scripts/):
    achievements_api_<game>.json   the API answer, unchanged
    achievements.json              merged: api_name, display name, description, hidden, percent

Run:  python -I -X utf8 fetch_achievements.py
"""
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


def curl(url: str) -> str:
    proc = subprocess.run(
        ["curl", "-sS", "-L", "--compressed", "--max-time", "60", "-A", UA,
         "-H", "Accept-Language: en-US,en;q=0.9", "-b", "Steam_Language=english", url],
        capture_output=True, check=True)
    return proc.stdout.decode("utf-8", errors="replace")


def find_achievement_groups(node):
    """Walk decoded JSON and yield every list stored under a key named 'achievements'."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "achievements" and isinstance(value, list) and value and isinstance(value[0], dict) \
                    and "api_name" in value[0]:
                yield value
            else:
                yield from find_achievement_groups(value)
    elif isinstance(node, list):
        for item in node:
            yield from find_achievement_groups(item)


def schema_from_page(page: str) -> list:
    """The page embeds ... "queryData":"<JSON string>" ...; decode that string and search it."""
    found = []
    for match in re.finditer(r'"queryData":("(?:[^"\\]|\\.)*")', page):
        try:
            inner = json.loads(json.loads(match.group(1)))
        except json.JSONDecodeError:
            continue
        for group in find_achievement_groups(inner):
            found.extend(group)
    if not found:  # the attribute may be HTML-escaped
        import html
        unescaped = html.unescape(page)
        for match in re.finditer(r'"queryData":("(?:[^"\\]|\\.)*")', unescaped):
            try:
                inner = json.loads(json.loads(match.group(1)))
            except json.JSONDecodeError:
                continue
            for group in find_achievement_groups(inner):
                found.extend(group)
    return found


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    merged = {"retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "games": {}}
    for game, appid in GAMES.items():
        api_url = f"https://api.steampowered.com/ISteamUserStats/GetGlobalAchievementPercentagesForApp/v2/?gameid={appid}"
        page_url = f"https://steamcommunity.com/stats/{appid}/achievements?l=english"
        api_text = curl(api_url)
        (DATA_DIR / f"achievements_api_{game}.json").write_text(api_text, encoding="utf-8")
        percents = {a["name"]: float(a["percent"])
                    for a in json.loads(api_text)["achievementpercentages"]["achievements"]}
        schema = {a["api_name"]: a for a in schema_from_page(curl(page_url))}
        rows = []
        for api_name, percent in sorted(percents.items(), key=lambda kv: -kv[1]):
            s = schema.get(api_name, {})
            rows.append({
                "api_name": api_name,
                "display_name": (s.get("name") or "").strip() or None,
                "description": (s.get("description") or "").strip() or None,
                "hidden": s.get("hidden"),
                "global_percent": percent,
            })
        merged["games"][game] = {"appid": appid, "api_url": api_url, "schema_url": page_url, "achievements": rows}
        for r in rows:
            print(f"{game:14s} {r['global_percent']:5.1f}%  {r['api_name']:34s} {r['display_name']!s:22s} {r['description']}")
    (DATA_DIR / "achievements.json").write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
