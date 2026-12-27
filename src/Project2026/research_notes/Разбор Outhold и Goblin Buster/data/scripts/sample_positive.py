#!/usr/bin/env python3
"""Draw the seeded random sample of positive Outhold reviews used for hand coding.

  python -I -X utf8 sample_positive.py            # prints the sample indices
  python -I -X utf8 sample_positive.py <out_dir>  # also writes the texts as reading files

Sample = random.Random(20261227).sample(sorted indices of voted_up reviews in outhold_reviews.json, 200).
"""
import json
import random
import sys
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent
SEED = 20261227
N = 200


def sample_indices():
    revs = json.loads((DATA_DIR / "outhold_reviews.json").read_text(encoding="utf-8"))
    pos = [i for i, r in enumerate(revs) if r["voted_up"]]
    return sorted(random.Random(SEED).sample(pos, N)), revs


if __name__ == "__main__":
    idx, revs = sample_indices()
    print(json.dumps(idx))
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        out.mkdir(parents=True, exist_ok=True)
        per = 100
        for part in range(0, len(idx), per):
            lines = []
            for i in idx[part:part + per]:
                r = revs[i]
                text = " ".join(r["review"].split())
                lines.append(f"[{i}|{r['language'][:3]}|{r['playtime_at_review_min'] / 60:.1f}h] {text}")
            (out / f"outhold_positive_sample_part{part // per + 1:02d}.txt").write_text("\n".join(lines), encoding="utf-8")
