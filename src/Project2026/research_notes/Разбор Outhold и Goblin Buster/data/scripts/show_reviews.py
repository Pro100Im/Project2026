#!/usr/bin/env python3
"""Print reviews by index (index = position in <game>_reviews.json), to check a quote or a hand code.

  python -I -X utf8 show_reviews.py outhold 98 615 1410 [--max 600]
  python -I -X utf8 show_reviews.py goblin_buster 21 93 --find "Long Rifle"
  python -I -X utf8 show_reviews.py outhold --grep "(level|stage) ?\\d+" [--width 80] [--sent pos|neg]   # regex, keyword in context
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent
FILES = {"outhold": "outhold_reviews.json", "goblin_buster": "goblin_buster_reviews.json"}


def main():
    args = sys.argv[1:]
    game = args[0]
    revs = json.loads((DATA_DIR / FILES[game]).read_text(encoding="utf-8"))
    max_chars = None
    find = None
    idx = []
    i = 1
    if "--grep" in args:
        k = args.index("--grep")
        rx = re.compile(args[k + 1], re.IGNORECASE)
        width = int(args[args.index("--width") + 1]) if "--width" in args else 80
        sent = args[args.index("--sent") + 1] if "--sent" in args else None
        n = 0
        for j, r in enumerate(revs):
            if sent == "pos" and not r["voted_up"] or sent == "neg" and r["voted_up"]:
                continue
            text = " ".join(r["review"].split())
            ms = list(rx.finditer(text))
            if not ms:
                continue
            n += 1
            shown_to = -1
            parts = []
            for m in ms:
                if m.start() < shown_to:
                    continue
                a, b = max(0, m.start() - width), min(len(text), m.end() + width)
                parts.append(text[a:b])
                shown_to = b
            print(f"[{j}|{r['language'][:3]}|{'+' if r['voted_up'] else '-'}|{r['playtime_at_review_min'] / 60:.1f}h] ..." + " ... ".join(parts) + "...")
        print(f"-- {n} reviews match")
        return
    while i < len(args):
        if args[i] == "--max":
            max_chars = int(args[i + 1]); i += 2
        elif args[i] == "--find":
            find = args[i + 1].lower(); i += 2
        else:
            idx.append(int(args[i])); i += 1
    if find and not idx:
        idx = [k for k, r in enumerate(revs) if find in r["review"].lower()]
    for k in idx:
        r = revs[k]
        text = " ".join(r["review"].split())
        if find:
            pos = text.lower().find(find)
            if pos < 0:
                continue
            w = max_chars or 300
            text = "..." + text[max(0, pos - w // 2): pos + w // 2] + "..."
        elif max_chars and len(text) > max_chars:
            text = text[:max_chars] + "..."
        date = datetime.fromtimestamp(r["timestamp_created"], tz=timezone.utc).strftime("%Y-%m-%d")
        print(f"[{k}] {date} lang={r['language']} {'UP' if r['voted_up'] else 'DOWN'} "
              f"at_review={r['playtime_at_review_min'] / 60:.1f}h forever={r['playtime_forever_min'] / 60:.1f}h "
              f"helpful={r.get('votes_up')} refunded={r.get('refunded')}")
        print("   " + text)
        if r.get("developer_response"):
            print("   DEV: " + " ".join(r["developer_response"].split())[: (max_chars or 2000)])


if __name__ == "__main__":
    main()
