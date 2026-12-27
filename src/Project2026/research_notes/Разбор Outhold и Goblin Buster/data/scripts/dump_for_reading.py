#!/usr/bin/env python3
"""Write the review samples that were read and coded by hand as plain-text files.

The index printed for each review is its position in <game>_reviews.json (sorted by
timestamp_created), so every hand-assigned code in manual_codes_*.json can be traced back.

Samples (the rule is the whole definition; nothing was picked by taste):
    goblin_buster_all       every review (164)
    outhold_negative        every review with voted_up = false
    outhold_positive_long   every review with voted_up = true and text length >= 600 characters

Run:  python -I -X utf8 dump_for_reading.py <output_dir> [max_chars_per_part]
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent


def line(idx, r):
    text = " / ".join(part.strip() for part in (r.get("review") or "").splitlines() if part.strip())
    flags = []
    if r.get("refunded"):
        flags.append("refunded")
    if r.get("received_for_free"):
        flags.append("free")
    if not r.get("steam_purchase"):
        flags.append("key")
    if r.get("developer_response"):
        flags.append("devreply")
    date = datetime.fromtimestamp(r["timestamp_created"], timezone.utc).strftime("%Y-%m-%d")
    return (f"[{idx}] {'POS' if r['voted_up'] else 'NEG'} {r['language']} "
            f"at={r['playtime_at_review_min'] / 60:.1f}h tot={r['playtime_forever_min'] / 60:.1f}h "
            f"{date} up={r.get('votes_up')} {' '.join(flags)} :: {text}")


def write_parts(out_dir, name, lines, max_chars):
    part, size, n = [], 0, 1
    for ln in lines:
        if part and size + len(ln) > max_chars:
            (out_dir / f"{name}_part{n:02d}.txt").write_text("\n\n".join(part), encoding="utf-8")
            part, size, n = [], 0, n + 1
        part.append(ln)
        size += len(ln)
    if part:
        (out_dir / f"{name}_part{n:02d}.txt").write_text("\n\n".join(part), encoding="utf-8")
    return n


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    out_dir = Path(sys.argv[1])
    max_chars = int(sys.argv[2]) if len(sys.argv) > 2 else 40000
    out_dir.mkdir(parents=True, exist_ok=True)
    gb = json.loads((DATA_DIR / "goblin_buster_reviews.json").read_text(encoding="utf-8"))
    oh = json.loads((DATA_DIR / "outhold_reviews.json").read_text(encoding="utf-8"))
    samples = {
        "goblin_buster_all": [line(i, r) for i, r in enumerate(gb)],
        "outhold_negative": [line(i, r) for i, r in enumerate(oh) if not r["voted_up"]],
        "outhold_positive_long": [line(i, r) for i, r in enumerate(oh)
                                  if r["voted_up"] and len(r.get("review") or "") >= 600],
    }
    for name, lines in samples.items():
        parts = write_parts(out_dir, name, lines, max_chars)
        print(f"{name}: {len(lines)} reviews, {sum(len(x) for x in lines)} chars, {parts} part(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
