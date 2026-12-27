#!/usr/bin/env python3
"""Which level numbers and which towers do reviewers name?

Two regex tallies over ALL reviews of both games (a review is counted once per
level number / per tower, however often it is named):

1. Level mentions. "level 7", "stage 9", "7th level", "уровень 5", "第9关",
   "ステージ9", "9 스테이지", "nivel 7", "niveau 7", "Level 7"... For Goblin
   Buster also the region names with a map number ("Everlasting Summer 4",
   "Eternal Summer 4", "Mines of Tharon 1", "Middle Lands 5").
   * raw      = the review names the level at all;
   * near_difficulty = a difficulty word (hard, stuck, wall, impossible, spike,
     can't beat, ... and their translations) stands within WINDOW characters of
     the level mention. This is only a pre-filter for hand reading:
     `--kwic-levels <game>` prints these snippets so each one can be read and
     classified by hand (the hand result is stored in level_wall_hand_coding.json).
   Limits: "10 levels" (a count) is excluded on purpose, but some languages mark
   a count and an ordinal the same way, so raw counts for level 10 (Outhold) are
   an upper bound; a range such as "levels 6-9" counts its two end points only.

2. Tower mentions. Name patterns per tower (English + the review's own
   language). `--kwic-towers <game>` prints every review that names a tower AND
   hits the keyword theme dominance_useless, for hand classification of which
   tower is called dominant and which useless (stored in
   tower_verdict_hand_coding.json).

Usage
-----
  python -I -X utf8 mentions_levels_towers.py                      # tables + mentions_levels_towers.json
  python -I -X utf8 mentions_levels_towers.py --kwic-levels outhold [width] [all]
  python -I -X utf8 mentions_levels_towers.py --kwic-towers goblin_buster [width] [all]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import keyword_themes as kt  # noqa: E402  (same folder; reuses theme_match and LANG_GROUP)

DATA_DIR = Path(__file__).resolve().parent.parent
GAMES = {"outhold": "outhold_reviews.json", "goblin_buster": "goblin_buster_reviews.json"}
WINDOW = 90

ORD_EN = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
          "ninth": 9, "tenth": 10}
ZH_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}

NOUN_EN = r"(?:levels?|lvls?|lv|stages?|maps?|missions?|worlds?)"
# (regex, kind) ; group 1 = number, optional group 2 = second end of a range
LEVEL_PATTERNS = [
    (re.compile(NOUN_EN + r"\.?\s*#?\s*(\d{1,2})(?:\s*(?:-|–|—|~|to|and|or|/|&|through|thru)\s*(?:" + NOUN_EN + r"\s*)?(\d{1,2}))?(?![\d%.,]?\d)(?!\s*(?:%|x\b|k\b|hours?|hrs?|h\b|min|waves?|times|tries|attempts))"), "num"),
    (re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)\s+(?:level|lvl|stage|map|mission)\b"), "num"),
    (re.compile(r"\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)\s+(?:level|lvl|stage|map|mission)\b"), "ord_en"),
    # Russian: "уровень 5", "5 уровень/уровне", "5-й/5-м/5-го/5-ом уровн...", "лвл 5", "5 лвл"
    (re.compile(r"(?:уров(?:ень|не|ня|ню|нем|ни)|лвл\w*|карт[аеуы]|этап\w*|мисси[яию])\s*№?\s*(\d{1,2})(?:\s*(?:-|–|—|и|или|по)\s*(\d{1,2}))?(?!\d)(?!\s*(?:%|час|мин|волн|раз))"), "num"),
    (re.compile(r"(?<!\d)(\d{1,2})\s*-?\s*(?:й|м|го|ом|ый|ой|ий|ем|ого)?\s*(?:уров(?:ень|не)\b|лвл\b|лвле\b)"), "num"),
    (re.compile(r"(?<!\d)(\d{1,2})\s*-\s*(?:й|м|го|ом|ый|ой|ий|ем|ого)\s*уровн"), "num"),
    # Chinese: 第9关 / 第九关 / 9-10关
    (re.compile(r"第\s*(\d{1,2})\s*[关關]"), "num"),
    (re.compile(r"第\s*([一二三四五六七八九十])\s*[关關]"), "zh"),
    (re.compile(r"(?<!\d)(\d{1,2})\s*[关關](?!卡)"), "num_amb"),
    # Japanese: ステージ9 / 9面 / レベル9 / 9ステージ目
    (re.compile(r"(?:ステージ|レベル|面)\s*(\d{1,2})(?!\d)"), "num"),
    (re.compile(r"(?<![\d全])(\d{1,2})\s*(?:面|ステージ目)"), "num"),
    # Korean: 9스테이지 / 스테이지 9 / 9탄 / 9판 / 레벨 9
    (re.compile(r"(?:스테이지|레벨|라운드)\s*(\d{1,2})(?!\d)"), "num"),
    (re.compile(r"(?<!\d)(\d{1,2})\s*(?:스테이지|탄\b|판\b|레벨|단계)"), "num"),
    # German / French / Spanish / Portuguese / Polish / Italian / Turkish
    (re.compile(r"(?:niveaux?|nivel(?:es)?|nível|niveis|níveis|fase|poziom\w*|livello|bölüm|seviye|kapitel|karte)\s*(\d{1,2})(?:\s*(?:-|–|a|à|e|y|i|und|bis)\s*(\d{1,2}))?(?!\d)(?!\s*(?:%|h\b|heures|horas|godzin|minut))"), "num"),
    (re.compile(r"(?<!\d)(\d{1,2})\s*\.\s*(?:level|bölüm|poziom)"), "num"),
]

# Goblin Buster regions (map numbers 1..5): a mention is "<region> <n>" or "<n>th ... <region>"
GB_REGIONS = {
    "middle_lands": [r"middle\s*lands?", r"mid\s*lands?", r"midlands?"],
    "everlasting_summer": [r"ever\s*lasting summer", r"eternal summer", r"endless summer", r"\bsummer", r"вечн\w+ лет\w+", r"永恒之夏", r"永夏", r"常夏", r"エバーラスティング", r"영원한 여름", r"ewige[rn]? sommer"],
    "mines_of_tharon": [r"mines? of tharon", r"tharon", r"\bmines?\b", r"шахт\w*", r"矿", r"礦", r"鉱山", r"광산", r"minen"],
    "hellfire_depths": [r"hellfire(?: depths)?", r"адск\w+ глубин\w*"],
}
GB_REGION_RX = {
    reg: [re.compile(r"(?:%s)\s*(?:map|level|stage|lvl)?\s*#?\s*(\d)(?!\d)" % "|".join(pats)),
          re.compile(r"(?:level|stage|map|lvl)\s*#?\s*(\d)\s*(?:of|in|on)\s*(?:the\s*)?['\"“”]?(?:%s)" % "|".join(pats)),
          re.compile(r"(\d)(?:st|nd|rd|th)\s*(?:level|stage|map)\s*(?:of|in|on)\s*(?:the\s*)?['\"“”]?(?:%s)" % "|".join(pats))]
    for reg, pats in GB_REGIONS.items()
}

DIFF_WORDS = re.compile(
    r"hard|difficult|stuck|wall|impossible|imposible|spike|can'?t (?:beat|pass|get|win|clear|progress|survive|even)|cannot|couldn'?t|unable|unbeatable|"
    r"brutal|tough|struggl|frustrat|ramp|jump|roadblock|bottleneck|brick|steep|rough|nightmare|insane|"
    r"сложн|трудн|тяжел|тяжк|застр|стен[аеу]|невозможн|не могу|не смог|не прой|затык|жоп|душн|"
    r"难|難|卡关|卡關|过不去|過不去|打不过|打不過|卡住|卡了|"
    r"難し|むずかし|詰ま|詰み|無理|きつ|キツ|壁|"
    r"어렵|어려|막히|막힘|벽|못 ?깨|빡세|"
    r"schwer|schwierig|unmöglich|festh|steck|hänge|"
    r"difficile|dur\b|dure\b|bloqu|coinc|"
    r"dif[ií]cil|atasc|trab|trav|complicad|"
    r"trudn|utkn|ścian|niemożliw",
    re.IGNORECASE)

TOWERS = {
    "outhold": {
        "arrow": [r"\barrows?\b", r"\barcher", r"\bbase tower\b", r"\bbasic tower\b", r"стрел", r"лучни", r"箭", r"弓", r"アロー", r"矢", r"화살", r"pfeil", r"fl[èe]che", r"flecha", r"strzał", r"łuczni"],
        "pulse_slow": [r"\bpulse", r"\bslow(?:ing)? tower", r"\bfrost", r"пульс", r"импульс", r"замедл\w* (?:башн|вышк|турел)", r"башн\w* замедл", r"脉冲", r"脈衝", r"减速塔", r"減速塔", r"パルス", r"펄스", r"슬로우", r"\bpuls", r"impuls", r"pulso", r"\bice tower", r"\bslow(?:ing|ness)? towers?", r"파동", r"замедляющ", r"緩速塔", r"缓速塔", r"减速", r"減速", r"spowalniaj", r"\baoe slow"],
        "lightning": [r"\blightning", r"\belectric", r"\btesla", r"\bshock tower", r"молни", r"электр", r"闪电", r"閃電", r"电塔", r"電塔", r"雷", r"ライトニング", r"電気", r"雷タワー", r"번개", r"전기", r"blitz", r"foudre", r"éclair", r"\brayo", r"\braio", r"błyskawic", r"piorun"],
        "fire": [r"\bfire tower", r"\bfire\b", r"\bflame", r"\bburn tower", r"огнен", r"огонь", r"огня", r"火塔", r"火焰", r"ファイア", r"炎", r"화염", r"불 ?타워", r"feuer", r"\bfeu\b", r"fuego", r"\bfogo", r"ogni", r"flamethrower", r"огнем[её]т", r"喷火", r"噴火", r"火の塔", r"lance-flammes", r"lanzallamas"],
        "bank": [r"\bbanks?\b", r"банк", r"银行", r"銀行", r"バンク", r"은행", r"banque", r"banco", r"金币塔", r"金幣塔", r"денежн\w+ башн", r"gold tower", r"money tower", r"coin tower"],
        "coin_cannon": [r"\b(?:coin|token|gold|money) cannon", r"\bcannon", r"пушк", r"炮", r"キャノン", r"大砲", r"캐논", r"대포", r"kanone", r"cañ[oó]n", r"canh[ãa]o", r"монетом[её]т", r"コインガン", r"コイン撃", r"денежн\w+ пушк", r"coin gun"],
    },
    "goblin_buster": {
        "archer": [r"\barcher", r"\barrow", r"\bbow\b", r"лучни", r"стрел", r"弓", r"箭", r"アーチャー", r"궁수", r"화살", r"bogen"],
        "frost": [r"\bfrost", r"\bice\b", r"\bfreez", r"лед", r"лёд", r"ледян", r"мороз", r"冰", r"氷", r"アイス", r"フロスト", r"얼음", r"\beis"],
        "cannon": [r"\bcannon", r"пушк", r"炮", r"大砲", r"キャノン", r"대포", r"kanone"],
        "fire": [r"\bfire\b", r"\bflame", r"огнен", r"огонь", r"огня", r"火", r"炎", r"ファイア", r"화염", r"feuer"],
        "poison": [r"\bpoison", r"\bnature\b", r"яд", r"毒", r"독\b", r"gift"],
        "warglaive": [r"\bglaive", r"\bwarglaive", r"ricochet", r"глеф", r"рикошет", r"弹射", r"彈射", r"グレイブ", r"跳弾"],
        "storm_monolith": [r"\bstorm", r"\bmonolith", r"\bmjol", r"\blightning tower", r"шторм", r"монолит", r"雷", r"闪电", r"ストーム"],
        "arcane_prism": [r"\bprism", r"\barcane", r"\blaser", r"\bbeam", r"призм", r"аркан", r"лазер", r"棱镜", r"激光", r"奥术", r"プリズム", r"レーザー"],
        "shadowspire": [r"shadow\s*spire", r"\bshadow", r"\bdark tower", r"\bdark\b", r"\bspire", r"corruption", r"long ?rifle", r"longshot", r"тен[ьи]", r"тьм", r"темн", r"тёмн", r"暗", r"影", r"シャドウ", r"闇", r"그림자", r"암흑", r"schatten", r"zinnen"],  # "Zinnentower": German "Zinne" = spire; assumed to be the Shadowspire
        "new_2_0_towers": [r"\bmeteor", r"frost tornado", r"\btornado", r"метеор", r"торнадо"],
    },
}


def load(game: str):
    return json.loads((DATA_DIR / GAMES[game]).read_text(encoding="utf-8"))


def level_mentions(text: str):
    """Return list of (level_number, start, end) for generic level mentions."""
    low = text.lower()
    out = []
    for rx, kind in LEVEL_PATTERNS:
        for m in rx.finditer(low):
            vals = []
            if kind == "ord_en":
                vals = [ORD_EN[m.group(1)]]
            elif kind == "zh":
                vals = [ZH_NUM[m.group(1)]]
            else:
                vals = [int(m.group(1))]
                if m.lastindex and m.lastindex >= 2 and m.group(2):
                    vals.append(int(m.group(2)))
            for v in vals:
                if 1 <= v <= 20:
                    out.append((v, m.start(), m.end()))
    return out


def gb_region_mentions(text: str):
    low = text.lower()
    out = []
    for reg, rxs in GB_REGION_RX.items():
        for rx in rxs:
            for m in rx.finditer(low):
                v = int(m.group(1))
                if 1 <= v <= 5:
                    out.append((f"{reg}_{v}", m.start(), m.end()))
    return out


def near_difficulty(text: str, start: int, end: int) -> bool:
    return bool(DIFF_WORDS.search(text[max(0, start - WINDOW): end + WINDOW]))


def tower_hits(game: str, text: str):
    low = text.lower()
    hits = {}
    for tower, pats in TOWERS[game].items():
        for p in pats:
            m = re.search(p, low)
            if m:
                hits[tower] = m
                break
    return hits


def snippet(text: str, start: int, end: int, width: int) -> str:
    s = text[max(0, start - width): end + width].replace("\n", " ⏎ ")
    return ("…" if start - width > 0 else "") + s + ("…" if end + width < len(text) else "")


def tally(game: str):
    revs = load(game)
    lv_raw, lv_diff = {}, {}
    tw = {}
    for i, r in enumerate(revs):
        text = r.get("review") or ""
        up = bool(r["voted_up"])
        ments = [(str(v), s, e) for v, s, e in level_mentions(text)]
        if game == "goblin_buster":
            ments += gb_region_mentions(text)
        seen_raw, seen_diff = set(), set()
        for key, s, e in ments:
            if key not in seen_raw:
                seen_raw.add(key)
                d = lv_raw.setdefault(key, {"reviews": 0, "positive": 0, "negative": 0})
                d["reviews"] += 1
                d["positive" if up else "negative"] += 1
            if key not in seen_diff and near_difficulty(text, s, e):
                seen_diff.add(key)
                d = lv_diff.setdefault(key, {"reviews": 0, "positive": 0, "negative": 0})
                d["reviews"] += 1
                d["positive" if up else "negative"] += 1
        dom = kt.theme_match("dominance_useless", text, r["language"]) is not None
        for tower in tower_hits(game, text):
            d = tw.setdefault(tower, {"reviews": 0, "positive": 0, "negative": 0, "with_dominance_keyword": 0})
            d["reviews"] += 1
            d["positive" if up else "negative"] += 1
            if dom:
                d["with_dominance_keyword"] += 1
    return {"n_reviews": len(revs), "level_mentions_raw": lv_raw, "level_mentions_near_difficulty_word": lv_diff,
            "tower_mentions": tw}


def sort_key(k: str):
    return (0, int(k), "") if k.isdigit() else (1, 0, k)


def main():
    args = sys.argv[1:]
    if args and args[0] == "--kwic-levels":
        game = args[1]
        width = int(args[2]) if len(args) > 2 else 140
        show_all = len(args) > 3 and args[3] == "all"   # every level mention, not only those near a difficulty word
        revs = load(game)
        n = 0
        for i, r in enumerate(revs):
            text = r.get("review") or ""
            ments = [(str(v), s, e) for v, s, e in level_mentions(text)]
            if game == "goblin_buster":
                ments += gb_region_mentions(text)
            done = set()
            for key, s, e in sorted(ments, key=lambda x: x[1]):
                if key in done or not (show_all or near_difficulty(text, s, e)):
                    continue
                done.add(key)
                n += 1
                print(f"[{i}|{r['language'][:5]}|{'+' if r['voted_up'] else '-'}|{r['playtime_at_review_min'] / 60:.1f}h] L{key}: {snippet(text, s, e, width)}")
        print(f"-- {n} snippets")
        return
    if args and args[0] == "--kwic-towers":
        game = args[1]
        width = int(args[2]) if len(args) > 2 else 130
        show_all = len(args) > 3 and args[3] == "all"   # every review naming a tower, not only dominance-keyword hits
        revs = load(game)
        n = 0
        for i, r in enumerate(revs):
            text = r.get("review") or ""
            if not show_all and kt.theme_match("dominance_useless", text, r["language"]) is None:
                continue
            hits = tower_hits(game, text)
            if not hits:
                continue
            n += 1
            print(f"[{i}|{r['language'][:5]}|{'+' if r['voted_up'] else '-'}|{r['playtime_at_review_min'] / 60:.1f}h] towers={','.join(hits)}")
            shown = []
            for tower, m in sorted(hits.items(), key=lambda kv: kv[1].start()):
                if any(abs(m.start() - s) < width for s in shown):
                    continue
                shown.append(m.start())
                print("     " + snippet(text, m.start(), m.end(), width))
        print(f"-- {n} reviews")
        return

    out = {"method": __doc__, "window_chars": WINDOW}
    for game in GAMES:
        res = tally(game)
        out[game] = res
        print(f"=== {game}: n={res['n_reviews']}")
        print("level        raw (pos/neg)     near difficulty word (pos/neg)")
        keys = sorted(set(res["level_mentions_raw"]) | set(res["level_mentions_near_difficulty_word"]), key=sort_key)
        for k in keys:
            a = res["level_mentions_raw"].get(k, {"reviews": 0, "positive": 0, "negative": 0})
            b = res["level_mentions_near_difficulty_word"].get(k, {"reviews": 0, "positive": 0, "negative": 0})
            print(f"{k:<24}{a['reviews']:>4} ({a['positive']}/{a['negative']})      {b['reviews']:>4} ({b['positive']}/{b['negative']})")
        print("tower            reviews (pos/neg)   with dominance keyword")
        for k, a in sorted(res["tower_mentions"].items(), key=lambda kv: -kv[1]["reviews"]):
            print(f"{k:<18}{a['reviews']:>4} ({a['positive']}/{a['negative']})      {a['with_dominance_keyword']:>4}")
    (DATA_DIR / "mentions_levels_towers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written mentions_levels_towers.json")


if __name__ == "__main__":
    main()
