#!/usr/bin/env python3
"""Steam curator verdicts for both games -> curators_summary.json

Sources (public store pages, no login):
  * https://store.steampowered.com/app/<appid>/  ("N Curators have reviewed this product")
  * https://store.steampowered.com/curators/curatorsreviewing/?appid=<appid>       (all)
    .../curatorsrecommending/ , .../curatorsnotrecommending/ , .../curatorsinformative/
    -> the "total_count" given to InitCuratorsInfinitScrolling on each page
  * https://store.steampowered.com/curators/ajaxgetcurators/render/?filter=top_curators_reviewing&appid=<appid>&start=0&count=50
    -> g_rgTopCurators: for every curator the blurb written for this app, its
       recommendation_state (0 recommended, 1 not recommended, 2 informational),
       the date and the curator's follower count.

Stored per curator: blurb text, state, date, follower count. Curator names,
group ids and account ids are NOT stored.

Usage:  python -I -X utf8 fetch_curators.py
"""
from __future__ import annotations

import datetime
import json
import re
import time
import urllib.request
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent
APPS = {"outhold": 3767740, "goblin_buster": 2482250}
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
STATE = {0: "recommended", 1: "not_recommended", 2: "informational"}


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept-Language": "en-US,en;q=0.9",
        "Cookie": "birthtime=568022401; lastagecheckage=1-0-1988; wants_mature_content=1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def main():
    out = {"retrieved_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00"),
           "method": __doc__}
    for game, appid in APPS.items():
        res = {"appid": appid}
        store_url = f"https://store.steampowered.com/app/{appid}/?l=english&cc=us"
        m = re.search(r"([\d,]+) Curators? ha(?:ve|s) reviewed this product", get(store_url))
        res["store_page_url"] = store_url
        res["store_page_curators_have_reviewed"] = int(m.group(1).replace(",", "")) if m else None
        time.sleep(1)
        res["list_pages_total_count"] = {}
        for kind in ("curatorsreviewing", "curatorsrecommending", "curatorsnotrecommending", "curatorsinformative"):
            url = f"https://store.steampowered.com/curators/{kind}/?appid={appid}&l=english"
            m = re.search(r'InitCuratorsInfinitScrolling\( \{[^}]*"total_count":(\d+)', get(url))
            res["list_pages_total_count"][kind] = {"url": url, "total_count": int(m.group(1)) if m else None}
            time.sleep(1)
        url = (f"https://store.steampowered.com/curators/ajaxgetcurators/render/?query=&start=0&count=50"
               f"&dynamic_data=&filter=top_curators_reviewing&appid={appid}&l=english")
        d = json.loads(get(url))
        m = re.search(r"var g_rgTopCurators = (\[.*?\]);\s*\n", d.get("results_html", ""), re.S)
        curators = json.loads(m.group(1)) if m else []
        rows = []
        for c in curators:
            for rec in c.get("m_rgAppRecommendations", []):
                if int(rec.get("appid", 0)) == appid:
                    rows.append({
                        "state": STATE.get(int(rec.get("recommendation_state", -1)), str(rec.get("recommendation_state"))),
                        "date": datetime.datetime.fromtimestamp(int(rec["time_recommended"]), datetime.timezone.utc).strftime("%Y-%m-%d"),
                        "curator_followers": c.get("total_followers"),
                        "received_for_free": bool(rec.get("received_for_free")),
                        "received_compensation": bool(rec.get("received_compensation")),
                        "blurb": rec.get("blurb", ""),
                    })
        rows.sort(key=lambda r: -(r["curator_followers"] or 0))
        res["ajax_url"] = url
        res["ajax_total_count"] = d.get("total_count")
        res["curators_returned"] = len(curators)
        res["blurbs_for_this_app"] = rows
        res["states_in_returned_blurbs"] = {s: sum(1 for r in rows if r["state"] == s) for s in sorted({r["state"] for r in rows})}
        out[game] = res
        print(game, res["store_page_curators_have_reviewed"], {k: v["total_count"] for k, v in res["list_pages_total_count"].items()},
              "blurbs:", len(rows), res["states_in_returned_blurbs"])
        for r in rows:
            print("   ", r["state"], r["date"], r["curator_followers"], "|", r["blurb"][:230].replace("\n", " "))
        time.sleep(1)
    (DATA_DIR / "curators_summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written curators_summary.json")


if __name__ == "__main__":
    main()
