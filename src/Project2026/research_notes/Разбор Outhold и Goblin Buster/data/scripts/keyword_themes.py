#!/usr/bin/env python3
"""Keyword theme counts over ALL reviews of both games.

Method
------
* A review "hits" a theme when at least one regular expression of the theme
  matches its lower-cased text. A review is counted once per theme however many
  times the words occur. A review can hit several themes.
* The English patterns ("all") are applied to every review, whatever its
  language tag, because English game terms (bug, grind, OP, demo...) are used in
  every language. The other pattern lists are applied only to reviews whose
  Steam language tag belongs to that group (see LANG_GROUP).
* Languages with no pattern list of their own (Turkish, Italian, Czech,
  Hungarian, Dutch and a few single reviews) are matched with the English
  patterns only, so their themes are under-counted.
* A hit is a MENTION of the topic, not a complaint or a praise. The split by
  the reviewer's thumb (voted_up) is given as a rough proxy for direction.
* Limits: no negation handling ("not grindy" hits grind), homonyms (the Slow
  status effect hits "slow", "challenge" as difficulty hits challenge modes),
  and short reviews carry no themes at all. The script therefore also reports
  how the keyword themes agree with the hand codes (see count_manual_codes.py
  and the manual_codes_*.json files) on the hand-coded reviews.

Usage
-----
  python -I -X utf8 keyword_themes.py                 # counts -> keyword_theme_counts.json
  python -I -X utf8 keyword_themes.py --kwic outhold dominance_useless [--sent neg|pos] [--max 80] [--width 90]
  python -I -X utf8 keyword_themes.py --disagree outhold wall_stuck_too_hard [width]   # keyword hit, no hand code
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent
GAMES = {"outhold": "outhold_reviews.json", "goblin_buster": "goblin_buster_reviews.json"}

LANG_GROUP = {
    "russian": "ru", "ukrainian": "ru",
    "schinese": "zh", "tchinese": "zh",
    "japanese": "ja", "koreana": "ko",
    "german": "de", "french": "fr",
    "spanish": "es", "latam": "es",
    "brazilian": "pt", "portuguese": "pt",
    "polish": "pl",
}

# theme -> {group: [regex, ...]}; "all" = applied to every review.
THEMES: dict[str, dict[str, list[str]]] = {
    "length_content": {
        "all": [r"\bshort(er|ish)?\b", r"\blength\b", r"\bcontent\b", r"\bmore (levels|maps|stages|towers)\b",
                r"\b(only|just) (\d+|ten|nine|thirteen) (levels|maps|stages)\b", r"\b\d+ (levels|maps|stages)\b",
                r"\b(over|ends?|ended|finished) (too|so|very) (quick|quickly|soon|fast)\b", r"\bbrief\b", r"\blongevity\b"],
        "ru": [r"коротк", r"контент", r"мало уровн", r"маловато", r"на (один|пару|1|2|два) вечер", r"на вечер",
               r"продолжительност", r"быстро заканч", r"быстро законч", r"хотелось бы больше", r"больше уровн"],
        "zh": [r"太短", r"流程", r"内容太少", r"內容太少", r"内容少", r"內容少", r"内容不多", r"內容不多", r"体量", r"體量",
               r"关卡少", r"關卡少", r"关卡太少", r"關卡太少", r"只有\d+关", r"只有\d+關", r"时长", r"時長", r"内容不足", r"內容不足"],
        "ja": [r"短い", r"短め", r"短かっ", r"ボリューム", r"ステージ数", r"ステージが少", r"すぐ終わ", r"あっさり", r"内容が薄", r"物足りな"],
        "ko": [r"짧", r"분량", r"볼륨", r"콘텐츠", r"컨텐츠", r"스테이지가 적", r"금방 끝"],
        "de": [r"kurz", r"umfang", r"inhalt", r"content", r"zu wenig", r"mehr level", r"mehr karten", r"spielzeit"],
        "fr": [r"\bcourt", r"contenu", r"durée de vie", r"trop peu", r"plus de niveaux"],
        "es": [r"\bcort[oa]s?\b", r"contenido", r"duración", r"duracion", r"más niveles", r"mas niveles"],
        "pt": [r"\bcurt[oa]s?\b", r"conteúdo", r"conteudo", r"duração", r"duracao", r"mais fases", r"mais níveis"],
        "pl": [r"krótk", r"zawartoś", r"treści", r"za mało", r"więcej poziom"],
    },
    "demo": {
        "all": [r"\bdemo\b"],
        "ru": [r"демо", r"демк"], "zh": [r"试玩", r"試玩"], "ja": [r"体験版", r"デモ"], "ko": [r"데모", r"체험판"],
        "fr": [r"démo"],
    },
    "price_value": {
        "all": [r"\bpric(e|ed|ey|ing|es)\b", r"\boverpriced\b", r"\bworth\b", r"\bmoney\b", r"\bcheap\b", r"\bexpensive\b",
                r"\bsale\b", r"\bdiscount", r"\bbucks?\b", r"\bdollars?\b", r"[$€£]\s?\d", r"\d\s?(usd|eur|€|\$|£)",
                r"\bvalue\b", r"\bbang for\b"],
        "ru": [r"цен[аеуыой]\b", r"ценник", r"деньг", r"денег", r"скидк", r"руб", r"дорого\b", r"дороговат", r"дешев", r"дёшев", r"окуп"],
        "zh": [r"价格", r"價格", r"值得", r"性价比", r"性價比", r"贵", r"貴", r"便宜", r"块钱", r"塊錢", r"\d+\s*元", r"打折", r"折扣",
               r"史低", r"定价", r"定價", r"售价", r"售價", r"值这个价", r"不值"],
        "ja": [r"値段", r"価格", r"コスパ", r"安い", r"安く", r"割高", r"\d+\s*円", r"セール", r"ワンコイン"],
        "ko": [r"가격", r"가성비", r"돈값", r"돈이 아깝", r"돈 아깝", r"세일", r"할인", r"비싸", r"저렴", r"\d+\s*원", r"값어치", r"제값"],
        "de": [r"preis", r"\bgeld\b", r"euro", r"\bwert\b", r"teuer", r"günstig", r"guenstig", r"angebot", r"rabatt"],
        "fr": [r"\bprix\b", r"argent", r"euros?\b", r"\bvaut\b", r"\bcher\b", r"\bchère\b", r"\bsoldes?\b", r"\bpromo", r"rapport qualité"],
        "es": [r"precio", r"dinero", r"vale la pena", r"barato", r"\bcaro\b", r"oferta", r"rebaja", r"euros?\b", r"d[oó]lares"],
        "pt": [r"preço", r"preco", r"dinheiro", r"vale a pena", r"barato", r"\bcaro\b", r"promoção", r"promocao", r"reais\b", r"r\$"],
        "pl": [r"\bcen[aęyie]\b", r"pieni", r"\bwart", r"tani", r"\bdrog[io]", r"promocj", r"zł\b", r"złot"],
    },
    "too_easy": {
        "all": [r"\b(too|very|pretty|really|quite|way too|so|super|fairly|rather|extremely|kinda|incredibly|ridiculously) easy\b",
                r"\bno (real )?challenge\b", r"\b(not|isn't|isnt|wasn't|wasnt) (very |that |really |too )?(challenging|difficult|hard)\b",
                r"\btrivial", r"\bbreeze\b", r"\bcakewalk\b", r"\bfaceroll", r"\bno difficulty\b",
                r"\blacks? (of |any |in )?(challenge|difficulty)\b", r"\b(easy|easier) (game|levels?|to beat|to win|to complete|to finish)\b"],
        "ru": [r"слишком легк", r"слишком прост", r"очень легк", r"очень прост", r"легко проход", r"никакой сложности", r"нет сложности",
               r"не сложн", r"несложн", r"\bизи\b", r"без проблем", r"элементарн"],
        "zh": [r"太简单", r"太簡單", r"很简单", r"很簡單", r"没难度", r"沒難度", r"没有难度", r"沒有難度", r"毫无难度", r"无脑", r"無腦", r"没挑战", r"沒挑戰", r"难度低", r"難度低"],
        "ja": [r"簡単", r"ぬるい", r"ヌルい", r"難易度が低", r"難易度は低", r"易しい", r"楽勝", r"歯ごたえがな"],
        "ko": [r"너무 쉽", r"쉬움", r"쉬운", r"쉽다", r"쉬워", r"난이도가 낮", r"난이도는 낮"],
        "de": [r"zu einfach", r"sehr einfach", r"zu leicht", r"sehr leicht", r"keine herausforderung", r"anspruchslos"],
        "fr": [r"trop facile", r"très facile", r"tres facile", r"aucun défi", r"aucune difficulté", r"pas de challenge", r"sans difficulté"],
        "es": [r"demasiado fácil", r"muy fácil", r"muy facil", r"sin dificultad", r"ningún reto", r"ningun reto", r"sin reto"],
        "pt": [r"muito fácil", r"muito facil", r"fácil demais", r"facil demais", r"sem dificuldade", r"sem desafio"],
        "pl": [r"za łatw", r"zbyt łatw", r"bardzo łatw", r"bez wyzwani", r"banaln"],
    },
    "wall_stuck_too_hard": {
        "all": [r"\bwalls?\b", r"\bspikes?\b", r"\bstuck\b", r"\bimpossible\b", r"\bunbeatable\b",
                r"\b(can't|cant|cannot|couldn't|couldnt|could not|unable to) (beat|pass|progress|win|complete|clear|finish|get past|get through|advance)\b",
                r"\btoo (hard|difficult)\b", r"\b(difficulty|hard) (curve|spike|jump|wall|ramp)\b", r"\broadblock", r"\bbottleneck",
                r"\bunfair\b", r"\bfrustrat"],
        "ru": [r"застр[яе]", r"невозможно", r"непроходим", r"не пройти", r"не могу пройти", r"не смог пройти", r"слишком сложн",
               r"скачок сложност", r"скач(ок|ки) сложност", r"стен[ауы]\b", r"стопор", r"тупик", r"уп[её]рся", r"упира", r"затык"],
        "zh": [r"卡关", r"卡關", r"卡住", r"太难", r"太難", r"过不去", r"過不去", r"打不过", r"打不過", r"难度曲线", r"難度曲線", r"卡在", r"难度陡", r"過不了", r"过不了"],
        "ja": [r"詰む", r"詰んだ", r"詰み", r"詰まる", r"詰まっ", r"難しすぎ", r"クリアできな", r"進めな", r"壁"],
        "ko": [r"막히", r"막힘", r"막혀", r"너무 어렵", r"못 깨", r"못깨", r"불가능", r"벽"],
        "de": [r"zu schwer", r"unmöglich", r"unschaffbar", r"feststeck", r"stecke fest", r"hänge fest", r"nicht weiter", r"nicht schaffbar",
               r"schwierigkeitsspr", r"\bwand\b", r"mauer", r"frust"],
        "fr": [r"trop difficile", r"trop dur", r"impossible", r"bloqué", r"bloque", r"coincé", r"\bmur\b", r"pic de difficulté", r"frustr"],
        "es": [r"demasiado difícil", r"muy difícil", r"imposible", r"atascad", r"estancad", r"\bmuro\b", r"pico de dificultad", r"no puedo pasar", r"frustr"],
        "pt": [r"muito difícil", r"difícil demais", r"impossível", r"impossivel", r"travad", r"empacad", r"\bpreso\b", r"pico de dificuldade", r"não consigo passar", r"frustr"],
        "pl": [r"za trudn", r"zbyt trudn", r"niemożliw", r"utkn", r"ścian", r"skok trudności", r"frustr"],
    },
    "difficulty_any_mention": {
        "all": [r"\bdifficult(y|ies)?\b", r"\bhard(er|est)?\b", r"\bchalleng(e|ing)\b", r"\beas(y|ier|iest)\b", r"\btough"],
        "ru": [r"сложн", r"легк", r"лёгк", r"трудн", r"хардкор"],
        "zh": [r"难", r"難", r"简单", r"簡單"],
        "ja": [r"難易度", r"難し", r"簡単", r"易し"],
        "ko": [r"난이도", r"어렵", r"쉽", r"쉬"],
        "de": [r"schwer", r"schwierig", r"einfach", r"leicht", r"herausforder"],
        "fr": [r"difficil", r"difficult", r"facile", r"\bdur\b", r"défi"],
        "es": [r"difícil", r"dificil", r"dificultad", r"fácil", r"facil", r"\breto\b"],
        "pt": [r"difícil", r"dificil", r"dificuldade", r"fácil", r"facil", r"desafi"],
        "pl": [r"trudn", r"łatw", r"wyzwani"],
    },
    "grind_farm_replay": {
        "all": [r"\bgrind", r"\bfarm(ing|ed|s|able)?\b",
                r"\breplay(ing|ed)? (the |old |earlier |previous |same |easier |older |early )*(levels?|maps?|stages?)\b",
                r"\b(re-?do|re-?run|re-?play|repeat)(ing|ed|s)? (the |old |earlier |previous |same |easier |older |early )*(levels?|maps?|stages?|runs?)\b",
                r"\bover and over\b", r"\b(go|going|went) back to (the |old |earlier |previous |easier |older |early )*(levels?|maps?|stages?)\b"],
        "ru": [r"гринд", r"фарм", r"перепроход", r"переигрыва", r"по кругу", r"одно и то же", r"одни и те же уровни", r"задрачива"],
        "zh": [r"刷", r"肝", r"反复打", r"反覆打", r"重打"],
        "ja": [r"周回", r"稼ぎ", r"稼ぐ", r"稼げ", r"作業ゲー", r"作業感", r"繰り返", r"グラインド"],
        "ko": [r"노가다", r"파밍", r"반복", r"뺑뺑이", r"그라인드"],
        "de": [r"farmen", r"\bfarm", r"wiederhol", r"immer wieder"],
        "fr": [r"\bfarm", r"rejouer", r"refaire", r"recommenc", r"en boucle"],
        "es": [r"\bfarme", r"rejugar", r"repetir", r"una y otra vez"],
        "pt": [r"\bfarm", r"rejogar", r"repetir", r"várias vezes"],
        "pl": [r"\bfarm", r"powtarza", r"w kółko"],
    },
    "repetitive_boring": {
        "all": [r"\bboring\b", r"\bbored\b", r"\bboredom\b", r"\brepetitive\b", r"\bmonoton", r"\btedious\b", r"\btedium\b",
                r"\bchore\b", r"\bslog\b", r"\bdull\b", r"\bmindless\b", r"\bbland\b"],
        "ru": [r"скучн", r"скук", r"однообраз", r"монотон", r"нудн", r"надоед", r"надоел", r"уныл", r"рутин"],
        "zh": [r"无聊", r"無聊", r"重复", r"重複", r"枯燥", r"乏味", r"单调", r"單調"],
        "ja": [r"退屈", r"単調", r"飽き", r"つまらな", r"ダレ"],
        "ko": [r"지루", r"단조", r"노잼", r"질린", r"질림", r"재미없"],
        "de": [r"langweil", r"eintönig", r"\böde\b", r"stumpf"],
        "fr": [r"ennuy", r"répétitif", r"repetitif", r"lassant"],
        "es": [r"aburrid", r"repetitiv", r"monóton", r"tedios"],
        "pt": [r"\bchat[oa]\b", r"entedi", r"repetitiv", r"monóton", r"tedios"],
        "pl": [r"nudn", r"powtarzaln", r"nuży"],
    },
    "dominance_useless": {
        "all": [r"\boverpowered\b", r"(?<![-\w])op\b", r"\bbroken (build|combo|tower|strategy|synergy|upgrade)", r"\bgame[- ]breaking",
                r"\buseless\b", r"\bworthless\b", r"\bunderpowered\b", r"\btoo (weak|strong)\b", r"\bnerf", r"\bbuff(ed|s|ing)?\b",
                r"\bmeta\b", r"\bonly (viable|one build|one strategy|one tower|one way|way to)\b", r"\bbest (tower|build|strategy|combo)\b",
                r"\bcarr(y|ies|ied)\b", r"\bdominan", r"\bcheese", r"\bone[- ]tower\b", r"\bsingle tower\b", r"\bstrongest\b",
                r"\bno reason to (use|build|pick)\b", r"\bnever (use|used|need|needed|build|built)\b", r"\bviable\b", r"\bsteamroll",
                r"\bmust[- ]have\b", r"\bunderwhelming\b", r"\bfalls? off\b", r"\bweak(er|est)?\b"],
        "ru": [r"имб", r"дисбаланс", r"бесполез", r"слаб[аыо]\b", r"слабая", r"слишком сильн", r"сам(ая|ый|ое) сильн", r"ломает", r"\bмета\b",
               r"нерф", r"бафф", r"тащит", r"выносит", r"единственн(ый|ая|ое) (способ|билд|вариант)",
               r"нет смысла (ставить|строить|качать|использовать)", r"ненужн", r"не нужн[аыо]\b"],
        "zh": [r"太强", r"太強", r"无敌", r"無敵", r"没用", r"沒用", r"废物", r"廢物", r"鸡肋", r"雞肋", r"最强", r"最強", r"削弱", r"加强", r"加強",
               r"超模", r"强度", r"強度", r"失衡", r"一招鲜", r"没啥用", r"沒啥用"],
        "ja": [r"強すぎ", r"最強", r"一強", r"弱すぎ", r"使えな", r"不要", r"いらな", r"産廃", r"ぶっ壊れ", r"壊れ性能", r"ナーフ",
               r"だけで(クリア|勝て|十分|いい)", r"一択"],
        "ko": [r"사기", r"최강", r"쓸모없", r"쓰레기", r"너프", r"버프", r"원툴", r"만 쓰", r"만 박", r"약함", r"약해", r"너무 강", r"너무 쎄"],
        "de": [r"übermächtig", r"zu stark", r"nutzlos", r"unbrauchbar", r"zu schwach", r"stärkste", r"sinnlos"],
        "fr": [r"trop fort", r"surpuissant", r"inutile", r"trop faible", r"cheaté", r"pété"],
        "es": [r"demasiado fuerte", r"muy fuerte", r"\brot[oa]s?\b", r"inútil", r"inutil", r"débil", r"chetad"],
        "pt": [r"muito forte", r"forte demais", r"quebrad", r"inútil", r"inutil", r"\bfrac[oa]s?\b", r"apel[ãa]o", r"apelona"],
        "pl": [r"zbyt siln", r"za siln", r"bezużyteczn", r"za słab", r"zbyt słab", r"przegięt"],
    },
    "balance_word": {
        "all": [r"\bbalanc", r"\bunbalanc", r"\bimbalanc"],
        "ru": [r"баланс", r"сбалансир"], "zh": [r"平衡", r"失衡"], "ja": [r"バランス"], "ko": [r"밸런스", r"벨런스", r"밸런싱"],
        "de": [r"ausgewogen"], "fr": [r"équilibr", r"equilibr"], "es": [r"equilibr"], "pt": [r"equilíbr", r"equilibr"], "pl": [r"balans"],
    },
    "upgrade_tree": {
        "all": [r"\btrees?\b", r"\bskilltree\b", r"\btalents?\b", r"\bnodes?\b", r"\bmeta[- ]?progression\b",
                r"\bupgrade (map|web|grid|system|menu|screen)\b"],
        "ru": [r"древ", r"дерев", r"ветк", r"ветв", r"прокачк", r"талант"],
        "zh": [r"技能树", r"技能樹", r"科技树", r"科技樹", r"天赋", r"天賦", r"树", r"樹", r"加点", r"加點", r"点数", r"點數"],
        "ja": [r"ツリー", r"スキル"],
        "ko": [r"트리", r"특성"],
        "de": [r"baum", r"fähigkeiten"],
        "fr": [r"arbre", r"compétence"],
        "es": [r"árbol", r"arbol", r"talento", r"habilidades"],
        "pt": [r"árvore", r"arvore", r"talento", r"habilidades"],
        "pl": [r"drzewk", r"drzewo"],
    },
    "respec_refund_upgrades": {
        "all": [r"\brespec", r"\bre-spec", r"\brefund(ing|ed|s)? (all |my |your |the |of |every )*(upgrades?|points?|tokens?|skills?|tree|nodes?)\b",
                r"\breset(ting|s)? (all |my |your |the |every )*(upgrades?|points?|tree|skills?|talents?|build)\b", r"\breallocat", r"\bre-allocat",
                r"\bloadouts?\b", r"\bpresets?\b", r"\bfree refund", r"\brefund button\b", r"\brefund\b.{0,30}\b(upgrades?|tree|skills?|points?)\b",
                r"\b(upgrades?|tree|skills?|points?)\b.{0,30}\brefund"],
        "ru": [r"респек", r"сброс", r"сбрасыва", r"сбросить", r"перераспредел", r"перекач", r"возврат очков", r"вернуть очки", r"пресет"],
        "zh": [r"洗点", r"洗點", r"重置", r"重新加点", r"重新加點", r"重新分配", r"退点", r"退點", r"预设", r"預設"],
        "ja": [r"振り直し", r"振りなおし", r"リセット", r"リスペック", r"プリセット"],
        "ko": [r"초기화", r"리스펙", r"재분배", r"프리셋"],
        "de": [r"zurücksetz", r"neu verteil", r"umskill"],
        "fr": [r"réinitialis", r"reinitialis", r"redistribu"],
        "es": [r"reinici", r"reasign", r"restablec"],
        "pt": [r"reinici", r"redistribu", r"resetar"],
        "pl": [r"reset", r"zresetow"],
    },
    "map_level_design": {
        "all": [r"\bmaps?\b", r"\blevel design\b", r"\bpaths?\b", r"\bpathing\b", r"\blanes?\b", r"\blayouts?\b",
                r"\b(tower|building|placement|build) (slots?|spots?|spaces?|locations?)\b", r"\bplacement\b", r"\bmaz(e|es|ing)\b",
                r"\bspawn(s|ing|ed|er|ers)?\b", r"\broutes?\b", r"\bentrances?\b", r"\bchoke ?points?\b", r"\bpositioning\b"],
        "ru": [r"\bкарт[аыуе]?\b", r"картах", r"картам", r"дизайн уровн", r"левел.?дизайн", r"маршрут", r"дорожк", r"слот", r"расстановк",
               r"размещ", r"лабиринт", r"спавн"],
        "zh": [r"地图", r"地圖", r"关卡设计", r"關卡設計", r"路线", r"路線", r"塔位", r"路径", r"路徑", r"出怪口", r"摆放", r"擺放", r"布局", r"佈局"],
        "ja": [r"マップ", r"ステージ構成", r"ルート", r"配置", r"設置場所", r"通路", r"経路"],
        "ko": [r"맵", r"경로", r"배치", r"길목"],
        "de": [r"\bkarten?\b", r"leveldesign", r"pfad", r"platzier", r"bauplatz", r"bauplätze"],
        "fr": [r"\bcartes?\b", r"chemin", r"emplacement", r"parcours"],
        "es": [r"mapa", r"camino", r"\bruta", r"colocación", r"ubicaci"],
        "pt": [r"mapa", r"caminho", r"\brota", r"posicion"],
        "pl": [r"\bmap[aąyę]\b", r"ścieżk", r"\btras[ay]\b", r"rozmieszcz"],
    },
    "challenge_modes_endgame": {
        "all": [r"\btime ?trials?\b", r"\btoken[- ]limit", r"\bprestige\b", r"\bendless\b", r"\bend[- ]?game\b", r"\bpost[- ]?game\b",
                r"\bspeciali[sz]ation\b", r"\bbuild challenges?\b", r"\bchallenge modes?\b", r"\bchallenges\b", r"\bspeed ?run",
                r"\bhard mode\b", r"\bnew game ?\+", r"\bng\+", r"\bartifact levels?\b", r"\binfinite mode\b",
                r"\bafter (beating|finishing|completing) the (game|campaign|story|main)\b"],
        "ru": [r"испытани", r"чел+ендж", r"престиж", r"бесконечн", r"эндгейм", r"энд-гейм", r"на время", r"спидран", r"хардмод",
               r"сложный режим", r"после прохожден"],
        "zh": [r"挑战", r"挑戰", r"无尽", r"無盡", r"无限模式", r"终局", r"終局", r"限时", r"限時", r"计时", r"計時", r"声望", r"聲望", r"通关后", r"通關後", r"二周目"],
        "ja": [r"チャレンジ", r"エンドレス", r"タイムアタック", r"タイムトライアル", r"やり込み", r"やりこみ", r"クリア後", r"プレステージ", r"トークン制限"],
        "ko": [r"챌린지", r"도전 모드", r"무한 모드", r"무한모드", r"엔드리스", r"엔드게임", r"엔드 컨텐츠", r"엔드컨텐츠", r"프레스티지", r"타임어택", r"타임 트라이얼"],
        "de": [r"herausforderungen", r"endlos", r"zeitrennen", r"zeitlimit"],
        "fr": [r"\bdéfis\b", r"\bdefis\b", r"sans fin", r"contre[- ]la[- ]montre", r"\binfini"],
        "es": [r"desafíos", r"desafios", r"sin fin", r"infinito", r"contrarreloj", r"prestigio", r"\bretos\b"],
        "pt": [r"desafios", r"sem fim", r"infinito", r"contra o tempo", r"prestígio", r"prestigio"],
        "pl": [r"wyzwani", r"nieskończ", r"prestiż", r"na czas"],
    },
    "qol_speed_hotkeys_ui": {
        "all": [r"\bspeed (things |it |the game |up the game )?up\b", r"\bspeed-?up\b", r"\bgame ?speed\b", r"\bfast[- ]?forward", r"\b[234]x\b", r"\bx[234]\b",
                r"\bspeed (button|option|toggle|control|setting|multiplier)", r"\bauto[- ]?(start|wave|play|battle|next|call|send)",
                r"\bhotkeys?\b", r"\bshortcuts?\b", r"\bkeybind", r"\bkey ?bindings?\b", r"\bui\b", r"\bux\b", r"\binterface\b", r"\bqol\b",
                r"\bquality[- ]of[- ]life\b", r"\btooltips?\b", r"\bsearch (bar|function|feature|box|option)\b", r"\bcontroller\b",
                r"\bsteam ?deck\b", r"\bresolution\b", r"\bfullscreen\b", r"\bundo\b", r"\bpause\b"],
        "ru": [r"ускор", r"скорост[ьи] игр", r"перемотк", r"автостарт", r"авто-старт", r"автозапуск", r"горяч(ие|их) клавиш", r"хоткей",
               r"интерфейс", r"управлени", r"\bпоиск", r"\b[xх][234]\b", r"\b[234][xх]\b", r"пауз", r"разрешени"],
        "zh": [r"加速", r"倍速", r"快进", r"快進", r"快捷键", r"快捷鍵", r"界面", r"介面", r"自动开始", r"自動開始", r"分辨率", r"解析度", r"暂停", r"暫停"],
        "ja": [r"倍速", r"早送り", r"高速化", r"ショートカット", r"ホットキー", r"オート", r"インターフェース", r"解像度", r"操作性", r"一時停止"],
        "ko": [r"배속", r"단축키", r"자동 시작", r"자동시작", r"인터페이스", r"해상도", r"편의성", r"일시정지"],
        "de": [r"beschleunig", r"spielgeschwindigkeit", r"vorspul", r"tastenk", r"oberfläche", r"auflösung", r"bedienung"],
        "fr": [r"accélér", r"accelér", r"acceler", r"vitesse du jeu", r"raccourci", r"résolution", r"avance rapide"],
        "es": [r"acelerar", r"velocidad del juego", r"atajo", r"interfaz", r"resolución", r"pausa", r"avance rápido"],
        "pt": [r"acelerar", r"velocidade do jogo", r"atalho", r"resolução", r"pausa", r"avanço rápido"],
        "pl": [r"przyspiesz", r"prędkość gry", r"skrót", r"interfejs", r"rozdzielczo", r"pauz"],
    },
    "bugs_performance_saves": {
        "all": [r"\bbug(s|gy|ged)?\b", r"\bcrash", r"\blag(s|gy|ging|ged)?\b", r"\bfreez", r"\bfroze", r"\bfps\b", r"\bframe ?rate", r"\bframes\b",
                r"\bperformance\b", r"\bglitch", r"\bstutter", r"\bmemory leak", r"\bsoft[- ]?lock", r"\bunplayable\b",
                r"\b(lost|lose|losing|wiped|deleted|corrupt\w*|erased?) .{0,25}\b(save|progress|data)\b",
                r"\bsave (file|data)? ?(got |was |is )?(lost|wiped|deleted|corrupt|gone|reset)", r"\b(won't|wont|doesn't|doesnt|does not) (start|launch|open)\b",
                r"\bblack screen\b", r"\b(poorly|badly|not) optimi[sz]ed\b"],
        "ru": [r"\bбаг", r"вылет", r"\bлаг", r"завис", r"фриз", r"тормоз", r"оптимизац", r"краш", r"слетел", r"слетает", r"сейв", r"сохранени"],
        "zh": [r"崩溃", r"崩潰", r"卡顿", r"卡頓", r"闪退", r"閃退", r"掉帧", r"掉幀", r"存档", r"存檔", r"优化", r"優化", r"卡死", r"报错", r"報錯", r"内存", r"內存", r"記憶體"],
        "ja": [r"バグ", r"クラッシュ", r"フリーズ", r"重い", r"重く", r"落ちる", r"落ちた", r"セーブ", r"不具合", r"処理落ち", r"固ま"],
        "ko": [r"버그", r"튕", r"렉", r"멈춤", r"멈춰", r"세이브", r"저장", r"최적화", r"크래시", r"프리징"],
        "de": [r"absturz", r"abstürz", r"abgestürzt", r"ruckel", r"hängt sich", r"fehler", r"speicherstand", r"spielstand", r"friert"],
        "fr": [r"\bplant", r"ralentissement", r"sauvegarde", r"gèle"],
        "es": [r"\berror", r"cuelga", r"guardado", r"rendimiento", r"congel"],
        "pt": [r"\berro\b", r"\btrava", r"travou", r"salvamento", r"desempenho", r"congel"],
        "pl": [r"błąd", r"błęd", r"zawiesz", r"wydajno", r"zacina"],
    },
    "idle_incremental_identity": {
        "all": [r"\bidle\b", r"\bidler\b", r"\bidling\b", r"\bafk\b", r"\bincremental", r"\bclicker\b", r"\boffline\b", r"\bmisleading\b",
                r"\bmislabel", r"\bfalse advertis", r"\btags?\b", r"\bnodebuster\b"],
        "ru": [r"айдл", r"\bидл", r"инкрементал", r"кликер", r"афк", r"оффлайн", r"офлайн", r"\bтег"],
        "zh": [r"放置", r"挂机", r"掛機", r"增量", r"点击", r"點擊"],
        "ja": [r"放置", r"インクリメンタル", r"クリッカー"],
        "ko": [r"방치", r"인크리멘탈", r"클리커"],
        "de": [r"inkrementell"], "fr": [r"incrémental"], "es": [r"ocios"], "pt": [r"ocios"], "pl": [r"inkrementaln"],
    },
    "strategy_depth_builds": {
        "all": [r"\bstrateg", r"\btactic", r"\bpuzzle", r"\bbrain", r"\bplanning\b", r"\bmin[- /]?max", r"\boptimi[sz]", r"\bsynerg",
                r"\billusion of choice\b", r"\bdepth\b", r"\bdeep\b", r"\bshallow\b", r"\bcombos?\b", r"\bcombinations?\b", r"\bthink(ing)?\b",
                r"\bbuild (variety|diversity|options)\b", r"\b(different|various|multiple|many|several) builds\b"],
        "ru": [r"стратег", r"тактик", r"головолом", r"думать", r"подумать", r"синерг", r"билд", r"оптимиз", r"комбинац", r"глубин", r"продум"],
        "zh": [r"策略", r"战术", r"戰術", r"解谜", r"解謎", r"搭配", r"思考", r"流派", r"构筑", r"構築", r"深度", r"动脑", r"動腦", r"组合", r"組合"],
        "ja": [r"戦略", r"戦術", r"パズル", r"考え", r"ビルド", r"シナジー", r"組み合わせ", r"奥深", r"頭を使"],
        "ko": [r"전략", r"전술", r"퍼즐", r"빌드", r"시너지", r"조합", r"머리", r"깊이"],
        "de": [r"taktik", r"rätsel", r"nachdenk", r"kombination", r"tiefe", r"tiefgang"],
        "fr": [r"stratég", r"tactique", r"réfléch", r"reflech", r"combinaison", r"profondeur"],
        "es": [r"estrateg", r"estratég", r"táctic", r"pensar", r"sinerg", r"puzle", r"combinaci", r"profundidad"],
        "pt": [r"estratég", r"estrateg", r"tátic", r"pensar", r"sinerg", r"quebra-cabeça", r"combina[cç]", r"profundidade"],
        "pl": [r"taktyk", r"myśl", r"łamigłów", r"kombinac", r"głębi"],
    },
    "fail_loop_attempts": {
        "all": [r"\bfirst (try|attempt|go|run)\b", r"\b(second|third|2nd|3rd) (try|attempt)\b", r"\battempts?\b", r"\btries\b", r"\bretr(y|ies|ying)\b",
                r"\b(designed|meant|supposed|expected|intended|forced|have|need|going) to (lose|fail|die)\b",
                r"\b(even|still) (if|when|though) you (lose|fail|die)\b", r"\b(losing|failing|dying|failure|loss|defeat) (still|is|isn't|gives?|grants?|rewards?|means?)\b",
                r"\bfail(ing)? (forward|early|often)\b", r"\bplaying to lose\b", r"\byou (will|'ll) (lose|fail|die)\b",
                r"\b(lose|fail|die) (a lot|repeatedly|over and over|again and again|multiple times|many times|several times|a few times)\b",
                r"\bno punishment\b", r"\bnot punish"],
        "ru": [r"с первого раза", r"с первой попытки", r"попыт", r"проигр", r"поражен", r"умира", r"провал", r"раз за разом", r"заново"],
        "zh": [r"失败", r"失敗", r"一次过", r"一次過", r"反复尝试", r"反覆嘗試", r"重来", r"重來", r"输了", r"輸了"],
        "ja": [r"失敗", r"初見", r"負け", r"リトライ", r"やり直", r"何度も", r"再挑戦", r"試行"],
        "ko": [r"실패", r"한 번에", r"한번에", r"재도전", r"여러 번", r"패배", r"죽으면"],
        "de": [r"beim ersten (mal|versuch)", r"versuch", r"verlier", r"verloren", r"scheiter", r"niederlage"],
        "fr": [r"du premier coup", r"première tentative", r"\bessais?\b", r"tentative", r"\bperd", r"échou", r"echou", r"défaite"],
        "es": [r"a la primera", r"primer intento", r"intento", r"perder", r"pierd", r"fallar", r"fracas", r"derrota"],
        "pt": [r"de primeira", r"primeira tentativa", r"tentativa", r"perder", r"\bperde", r"falhar", r"fracass", r"derrota"],
        "pl": [r"za pierwszym", r"\bprób", r"przegr", r"porażk"],
    },
    "slow_pace": {
        "all": [r"\b(too|very|so|really|pretty|quite|bit|little|extremely|painfully|incredibly|kinda|rather) slow\b",
                r"\bslow (start|pace|paced|burn|progress|progression|game|gameplay|at first|early|beginning|grind|going)\b", r"\bslowly\b",
                r"\bstarts? (off |out )?(very |really |a bit |quite |pretty |kinda )?slow\b", r"\bsluggish\b", r"\bwaiting\b", r"\bdrags?\b",
                r"\bdragging\b", r"\bsnail", r"\bpacing\b", r"\bpace\b"],
        "ru": [r"медленн", r"\bдолго\b", r"долгий", r"долгая", r"затянут", r"тягомот", r"ждать", r"ожидани", r"\bтемп"],
        "zh": [r"慢", r"节奏", r"節奏", r"等待", r"拖沓"],
        "ja": [r"遅い", r"遅く", r"テンポ", r"待ち時間", r"もっさり"],
        "ko": [r"느리", r"느림", r"느려", r"템포", r"기다"],
        "de": [r"langsam", r"\btempo\b", r"warten", r"zieht sich"],
        "fr": [r"\blente?s?\b", r"rythme", r"attendre", r"attente", r"traîne"],
        "es": [r"\blent[oa]s?\b", r"ritmo", r"esperar", r"espera\b"],
        "pt": [r"\blent[oa]s?\b", r"ritmo", r"esperar", r"espera\b", r"devagar"],
        "pl": [r"woln", r"\btempo\b", r"czeka", r"dłuży"],
    },
    "enemy_hp_scaling": {
        "all": [r"\bhp\b", r"\bhealth\b", r"\bhit ?points\b", r"\bsponge", r"\btank(y|ier|iness)\b", r"\bscal(e|es|ing|ed)\b", r"\binflat", r"\bbeefy\b"],
        "ru": [r"\bхп\b", r"здоровь", r"жирн", r"толст", r"губк", r"скейл", r"масштабир", r"живуч"],
        "zh": [r"血量", r"血厚", r"血条", r"血條", r"数值", r"數值", r"生命值", r"膨胀", r"膨脹"],
        "ja": [r"体力", r"耐久", r"硬い", r"硬く", r"インフレ"],
        "ko": [r"체력", r"피통", r"스케일", r"인플레"],
        "de": [r"lebenspunkte", r"skalier"], "fr": [r"points de vie", r"\bpv\b"], "es": [r"puntos de vida"], "pt": [r"pontos de vida"],
        "pl": [r"punkt(y|ów) życia", r"skalow"],
    },
    "resist_elements_enemy_variety": {
        "all": [r"\bresist", r"\bimmun", r"\barmou?r(ed)?\b", r"\bweakness", r"\bweak to\b", r"\bstrong against\b", r"\bdamage types?\b",
                r"\belement(s|al)?\b", r"\bbestiary\b", r"\b(enemy|enemies|mob|mobs|creep|creeps) (variety|types?|diversity)\b", r"\bsame enem",
                r"\bvariety of enem", r"\b(types?|kinds?) of enem"],
        "ru": [r"сопротивл", r"резист", r"иммун", r"брон[яиюе]\b", r"уязвим", r"слабост", r"стихи", r"элемент", r"разнообразие врагов",
               r"вид(ы|ов) врагов", r"тип(ы|ов) врагов", r"одни и те же враг", r"бестиари"],
        "zh": [r"抗性", r"免疫", r"护甲", r"護甲", r"弱点", r"弱點", r"元素", r"属性", r"屬性", r"克制", r"敌人种类", r"敵人種類", r"怪物种类", r"图鉴", r"圖鑑"],
        "ja": [r"耐性", r"弱点", r"属性", r"無効", r"アーマー", r"敵の種類", r"図鑑"],
        "ko": [r"내성", r"저항", r"면역", r"약점", r"속성", r"방어력", r"적 종류", r"도감"],
        "de": [r"rüstung", r"schwäche", r"gegnertyp", r"gegnerarten", r"bestiarium"],
        "fr": [r"résist", r"armure", r"faibless", r"élément", r"types d'ennemis", r"bestiaire"],
        "es": [r"inmun", r"armadura", r"debilidad", r"tipos de enemigos", r"bestiario"],
        "pt": [r"resistên", r"\bimun", r"armadura", r"fraqueza", r"tipos de inimigos", r"bestiário"],
        "pl": [r"odporn", r"pancerz", r"słaboś", r"żywioł", r"rodzaj(e|ów) wrog", r"bestiariusz"],
    },
    "art_sound": {
        "all": [r"\bart\b", r"\bart ?style\b", r"\bgraphics?\b", r"\bvisuals?\b", r"\bminimalis", r"\bmusic\b", r"\bsound(s|track)?\b", r"\bost\b",
                r"\baesthetic", r"\bpixel", r"\banimation"],
        "ru": [r"график", r"визуал", r"музык", r"звук", r"саундтрек", r"минимали", r"стилистик", r"\bарт\b", r"пиксел", r"анимац"],
        "zh": [r"画面", r"畫面", r"美术", r"美術", r"音乐", r"音樂", r"音效", r"画风", r"畫風", r"极简", r"極簡", r"像素"],
        "ja": [r"グラフィック", r"音楽", r"bgm", r"サウンド", r"見た目", r"ドット", r"ミニマル", r"演出", r"エフェクト"],
        "ko": [r"그래픽", r"음악", r"사운드", r"비주얼", r"도트", r"미니멀", r"브금"],
        "de": [r"grafik", r"musik", r"optik"], "fr": [r"graphi", r"musique", r"visuel"],
        "es": [r"gráfic", r"grafic", r"música", r"musica", r"sonido"], "pt": [r"gráfic", r"grafic", r"música", r"musica", r"\bsom\b"],
        "pl": [r"grafik", r"muzyk", r"dźwięk", r"wizualn"],
    },
    "fun_addictive_generic_praise": {
        "all": [r"\bfun\b", r"\baddict", r"\benjoy", r"\blove(d|s|ly)?\b", r"\bgreat\b", r"\bamazing\b", r"\bawesome\b", r"\bsatisfying\b",
                r"\brelax", r"\bchill\b", r"\bhooked\b", r"\bone more\b", r"\bexcellent\b", r"\bgood\b", r"\bnice\b", r"\bgem\b", r"\bperfect\b",
                r"\bfantastic\b", r"\bbrilliant\b", r"\brecommend"],
        "ru": [r"затяг", r"залип", r"весел", r"кайф", r"нравит", r"понрав", r"отличн", r"класс", r"шикарн", r"приятн", r"интересн", r"расслаб",
               r"хорош", r"годн", r"рекоменд", r"\bтоп\b", r"прикольн", r"крут"],
        "zh": [r"好玩", r"上头", r"上頭", r"有趣", r"上瘾", r"上癮", r"不错", r"不錯", r"爽", r"停不下来", r"停不下來", r"推荐", r"推薦", r"优秀", r"優秀", r"神作"],
        "ja": [r"面白", r"楽しい", r"楽しめ", r"楽しく", r"中毒", r"ハマ", r"良い", r"おすすめ", r"オススメ", r"気持ちいい", r"最高", r"神ゲー"],
        "ko": [r"재밌", r"재미있", r"중독", r"꿀잼", r"추천", r"순삭", r"좋", r"갓겜"],
        "de": [r"spaß", r"spass", r"süchtig", r"macht laune", r"\btoll", r"\bsuper\b", r"\bgut\b", r"\bgute[sr]?\b", r"empfehl", r"klasse", r"genial"],
        "fr": [r"amusant", r"addicti", r"sympa", r"génial", r"genial", r"excellent", r"plaisir", r"recommande", r"\bsuper\b", r"\bbon\b", r"très bon"],
        "es": [r"divertid", r"adictiv", r"genial", r"excelente", r"\bbuen", r"recomiend", r"entreten", r"\bvicio", r"gusta", r"gustó"],
        "pt": [r"divertid", r"viciante", r"\bvicia", r"genial", r"excelente", r"\bbom\b", r"\bboa\b", r"recomendo", r"gostei", r"ótimo", r"otimo"],
        "pl": [r"fajn", r"wciąga", r"polecam", r"świetn", r"\bsuper\b", r"przyjemn", r"dobr"],
    },
    # two "claim" groups, used for playtime-of-claimers statistics rather than as themes
    "claims_finished_campaign": {
        "all": [r"\b(beat|beaten|finished|completed|cleared|done with) (the |this )?(whole |entire |main |base )?(game|campaign|story|main game|it)\b",
                r"\b(beat|beaten|finished|completed|cleared) (all|every) (the |\d+ |ten |thirteen )?(levels?|maps?|stages?)\b",
                r"\b(finished|completed|beat) everything\b", r"\bgame (was |is )?(over|done|finished|completed) in\b", r"\bbeat it\b"],
        "ru": [r"прош[её]л", r"прошла\b", r"пройден", r"прошел", r"проходится за", r"закрыл", r"пробежал"],
        "zh": [r"通关", r"通關", r"打通"],
        "ja": [r"クリア"],
        "ko": [r"클리어", r"엔딩", r"깼"],
        "de": [r"durchgespielt", r"durch gespielt"],
        "fr": [r"terminé", r"\bfini\b", r"\bfinis\b"],
        "es": [r"terminad", r"terminé", r"completad", r"\bpasad[oa]\b", r"me lo pasé", r"me lo pase"],
        "pt": [r"zerei", r"zerad", r"terminei", r"finalizei", r"completei"],
        "pl": [r"przeszed", r"przeszł", r"ukończy", r"skończy"],
    },
    "claims_100_percent": {
        "all": [r"100 ?%", r"\ball (the |of the )?achievements\b", r"\bevery achievement\b", r"\bplatinum", r"\bcompletionist\b",
                r"\b(maxed|max) (out )?(everything|the tree|the upgrade tree|the skill tree|all)\b", r"\bfully (maxed|completed)\b", r"\bperfect game\b"],
        "ru": [r"все ачивк", r"все достижени", r"платин", r"на сто процент", r"всех достижени", r"все ачив"],
        "zh": [r"全成就", r"白金"],
        "ja": [r"全実績", r"実績コンプ", r"コンプ", r"全クリ"],
        "ko": [r"올클", r"모든 도전과제", r"전 도전과제", r"도전과제 100"],
        "de": [r"alle erfolge", r"alle achievements"],
        "fr": [r"tous les succès"], "es": [r"todos los logros"], "pt": [r"todas as conquistas", r"platinei"], "pl": [r"wszystkie osiągnięcia"],
    },
}

# keyword theme -> hand codes it should correspond to (used for the agreement table)
THEME_TO_CODES = {
    "length_content": ["SHORT-", "SHORTOK", "WISH_MORE"],
    "price_value": ["PRICE-", "PRICE+"],
    "too_easy": ["EASY-", "EASY+"],
    "wall_stuck_too_hard": ["WALL-"],
    "grind_farm_replay": ["GRIND-", "GRIND+"],
    "repetitive_boring": ["REPET-"],
    "dominance_useless": ["DOM-", "DOM+"],
    "upgrade_tree": ["TREE-", "TREE+"],
    "respec_refund_upgrades": ["RESPEC-", "RESPEC+"],
    "map_level_design": ["MAP-", "MAP+"],
    "challenge_modes_endgame": ["END-", "END+", "CHALL-", "CHALL+"],
    "qol_speed_hotkeys_ui": ["QOL-", "QOL+"],
    "bugs_performance_saves": ["BUG-", "SAVE-"],
    "idle_incremental_identity": ["IDLE-", "IDLE+", "NOTINCR-"],
    "strategy_depth_builds": ["NOSTRAT-", "PUZZLE-", "CHALLENGE+", "BUILD+", "STRAT+"],
    "fail_loop_attempts": ["FORCEDLOSS-", "LOSSPROG+"],
    "slow_pace": ["SLOW-", "PACE+"],
    "enemy_hp_scaling": ["HPSCALE-"],
    "art_sound": ["ART-", "ART+"],
}


def compile_themes():
    out = {}
    for theme, groups in THEMES.items():
        out[theme] = {g: [re.compile(p, re.IGNORECASE) for p in pats] for g, pats in groups.items()}
    return out


COMPILED = compile_themes()


def theme_match(theme: str, text: str, lang: str):
    """Return the first match object (or None) of the theme in the text."""
    groups = COMPILED[theme]
    low = text.lower()
    for rx in groups.get("all", []):
        m = rx.search(low)
        if m:
            return m
    g = LANG_GROUP.get(lang)
    if g:
        for rx in groups.get(g, []):
            m = rx.search(low)
            if m:
                return m
    return None


def load(game: str):
    return json.loads((DATA_DIR / GAMES[game]).read_text(encoding="utf-8"))


def quantile(sorted_vals, q):
    if not sorted_vals:
        return None
    pos = (len(sorted_vals) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def hours_summary(revs):
    vals = sorted(r["playtime_at_review_min"] / 60 for r in revs if r.get("playtime_at_review_min") is not None)
    if not vals:
        return {"n": 0}
    return {"n": len(vals), "p25": round(quantile(vals, .25), 2), "median": round(quantile(vals, .5), 2),
            "p75": round(quantile(vals, .75), 2), "p90": round(quantile(vals, .9), 2)}


def counts():
    result = {"_method": __doc__.split("Usage")[0].strip()}
    for game in GAMES:
        revs = load(game)
        n = len(revs)
        n_pos = sum(1 for r in revs if r["voted_up"])
        n_neg = n - n_pos
        with_text = [r for r in revs if len(r["review"].strip()) >= 50]
        game_out = {"n_reviews": n, "n_positive": n_pos, "n_negative": n_neg,
                    "n_reviews_50_chars_or_more": len(with_text),
                    "n_reviews_in_languages_without_own_keyword_list": sum(
                        1 for r in revs if r["language"] != "english" and r["language"] not in LANG_GROUP),
                    "themes": {}}
        hits_by_theme = {}
        for theme in THEMES:
            hit = [i for i, r in enumerate(revs) if theme_match(theme, r["review"], r["language"])]
            hits_by_theme[theme] = set(hit)
            pos = sum(1 for i in hit if revs[i]["voted_up"])
            neg = len(hit) - pos
            en = [i for i in hit if revs[i]["language"] == "english"]
            ru = [i for i in hit if revs[i]["language"] == "russian"]
            n_en = sum(1 for r in revs if r["language"] == "english")
            n_ru = sum(1 for r in revs if r["language"] == "russian")
            game_out["themes"][theme] = {
                "hits": len(hit),
                "share_of_all_reviews_pct": round(100 * len(hit) / n, 1),
                "hits_positive": pos,
                "share_of_positive_reviews_pct": round(100 * pos / n_pos, 1) if n_pos else None,
                "hits_negative": neg,
                "share_of_negative_reviews_pct": round(100 * neg / n_neg, 1) if n_neg else None,
                "negative_share_among_hits_pct": round(100 * neg / len(hit), 1) if hit else None,
                "hits_english": len(en), "share_of_english_reviews_pct": round(100 * len(en) / n_en, 1) if n_en else None,
                "hits_russian": len(ru), "share_of_russian_reviews_pct": round(100 * len(ru) / n_ru, 1) if n_ru else None,
                "playtime_at_review_hours_of_hits": hours_summary([revs[i] for i in hit]),
            }
        # playtime of reviewers that claim completion
        fin = hits_by_theme["claims_finished_campaign"]
        full = hits_by_theme["claims_100_percent"]
        game_out["claimers_playtime_hours"] = {
            "finished_campaign_not_100": hours_summary([revs[i] for i in fin - full]),
            "100_percent": hours_summary([revs[i] for i in full]),
            "100_percent_positive_only": hours_summary([revs[i] for i in full if revs[i]["voted_up"]]),
        }
        # agreement with hand codes
        agree = {}
        for mc_file, label in (("manual_codes_%s.json" % game, "all"), ("manual_codes_%s_negative.json" % game, "negative"),
                               ("manual_codes_%s_positive_sample.json" % game, "positive_sample")):
            p = DATA_DIR / mc_file
            if not p.exists():
                continue
            mc = json.loads(p.read_text(encoding="utf-8"))["codes"]
            coded = {int(k): set(v) for k, v in mc.items()}
            tbl = {}
            for theme, codes in THEME_TO_CODES.items():
                manual = {i for i, cs in coded.items() if cs & set(codes)}
                kw = hits_by_theme[theme] & set(coded)
                both = manual & kw
                tbl[theme] = {"hand_coded": len(manual), "keyword_hits": len(kw), "both": len(both),
                              "keyword_recall_pct": round(100 * len(both) / len(manual), 1) if manual else None,
                              "keyword_precision_pct": round(100 * len(both) / len(kw), 1) if kw else None}
            agree[label] = {"n_hand_coded_reviews": len(coded), "themes": tbl}
        game_out["agreement_with_hand_codes"] = agree
        result[game] = game_out
    (DATA_DIR / "keyword_theme_counts.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


def print_counts(result):
    for game in GAMES:
        g = result[game]
        print(f"\n=== {game}: n={g['n_reviews']} (pos {g['n_positive']}, neg {g['n_negative']}); >=50 chars: {g['n_reviews_50_chars_or_more']}; "
              f"no own keyword list: {g['n_reviews_in_languages_without_own_keyword_list']}")
        print(f"{'theme':34s} {'hits':>5s} {'%all':>6s} {'pos':>5s} {'%pos':>6s} {'neg':>5s} {'%neg':>6s} {'neg/hit%':>8s} {'en%':>6s} {'ru%':>6s} {'med h':>6s}")
        for theme, t in g["themes"].items():
            med = t["playtime_at_review_hours_of_hits"].get("median")
            print(f"{theme:34s} {t['hits']:5d} {t['share_of_all_reviews_pct']:6.1f} {t['hits_positive']:5d} {t['share_of_positive_reviews_pct']:6.1f} "
                  f"{t['hits_negative']:5d} {t['share_of_negative_reviews_pct']:6.1f} {str(t['negative_share_among_hits_pct']):>8s} "
                  f"{str(t['share_of_english_reviews_pct']):>6s} {str(t['share_of_russian_reviews_pct']):>6s} {str(med):>6s}")
        print("claimers playtime:", json.dumps(g["claimers_playtime_hours"]))
        for label, a in g["agreement_with_hand_codes"].items():
            print(f"-- agreement with hand codes ({label}, n={a['n_hand_coded_reviews']})")
            for theme, t in a["themes"].items():
                print(f"   {theme:34s} hand {t['hand_coded']:4d} kw {t['keyword_hits']:4d} both {t['both']:4d} "
                      f"recall {str(t['keyword_recall_pct']):>6s} precision {str(t['keyword_precision_pct']):>6s}")


def kwic(game, theme, sent=None, max_n=80, width=90):
    revs = load(game)
    shown = 0
    total = 0
    for i, r in enumerate(revs):
        if sent == "neg" and r["voted_up"]:
            continue
        if sent == "pos" and not r["voted_up"]:
            continue
        m = theme_match(theme, r["review"], r["language"])
        if not m:
            continue
        total += 1
        if shown >= max_n:
            continue
        shown += 1
        text = " ".join(r["review"].split())
        low = text.lower()
        m2 = None
        for g in ("all", LANG_GROUP.get(r["language"])):
            if not g:
                continue
            for rx in COMPILED[theme].get(g, []):
                m2 = rx.search(low)
                if m2:
                    break
            if m2:
                break
        s = max(0, m2.start() - width) if m2 else 0
        e = min(len(text), (m2.end() if m2 else 0) + width)
        print(f"[{i}|{r['language'][:3]}|{'+' if r['voted_up'] else '-'}|{r['playtime_at_review_min']/60:.1f}h] ...{text[s:e]}...")
    print(f"-- {total} hits, {shown} shown")


def disagree(game, theme, width=110):
    """Print hand-coded reviews where the keyword theme hits but none of the mapped hand codes was given."""
    revs = load(game)
    for mc_file in ("manual_codes_%s.json" % game, "manual_codes_%s_negative.json" % game,
                    "manual_codes_%s_positive_sample.json" % game):
        p = DATA_DIR / mc_file
        if not p.exists():
            continue
        mc = json.loads(p.read_text(encoding="utf-8"))["codes"]
        codes = set(THEME_TO_CODES[theme])
        n = 0
        for k in sorted(mc, key=int):
            i = int(k)
            r = revs[i]
            if set(mc[k]) & codes:
                continue
            if not theme_match(theme, r["review"], r["language"]):
                continue
            n += 1
            text = " ".join(r["review"].split())
            low = text.lower()
            m2 = None
            for g in ("all", LANG_GROUP.get(r["language"])):
                if not g:
                    continue
                for rx in COMPILED[theme].get(g, []):
                    m2 = rx.search(low)
                    if m2:
                        break
                if m2:
                    break
            s_ = max(0, m2.start() - width)
            e_ = min(len(text), m2.end() + width)
            print(f"[{i}|{r['language'][:3]}|{'+' if r['voted_up'] else '-'}|{r['playtime_at_review_min']/60:.1f}h|{','.join(mc[k])}] ...{text[s_:e_]}...")
        print(f"-- {mc_file}: {n} keyword hits of '{theme}' without hand code {sorted(codes)}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--disagree":
        disagree(args[1], args[2], int(args[3]) if len(args) > 3 else 110)
    elif args and args[0] == "--kwic":
        game, theme = args[1], args[2]
        sent = None
        max_n, width = 80, 90
        rest = args[3:]
        while rest:
            if rest[0] == "--sent":
                sent = rest[1]; rest = rest[2:]
            elif rest[0] == "--max":
                max_n = int(rest[1]); rest = rest[2:]
            elif rest[0] == "--width":
                width = int(rest[1]); rest = rest[2:]
            else:
                rest = rest[1:]
        kwic(game, theme, sent, max_n, width)
    else:
        print_counts(counts())
