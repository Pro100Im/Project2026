# Goblin Buster: Incremental Tower Defense — level-by-level map catalogue (state as of 27 Dec 2026)

Conventions used in every section:

- Level codes: ML1–ML5 = Middle Lands 1–5 (global levels 1–5), ES1–ES5 = Everlasting Summer 1–5 (levels 6–10), MT1–MT3 = Mines of Tharon 1–3 (levels 11–13), HD = Hellfire Depths (3 maps added in v2.0, 29 Sep 2026).
- All image files are in `images/goblin-buster/` and start with `map_`. `map_pano_*` files are **my own composites**: full-map panoramas stitched from 1080p YouTube frames (HUD masked, median of many frames). They are not published images. Known defects: right third of `map_pano_ML5…` is ghosted, right half of `map_pano_MT1…` is shifted by ≈370 px, the base appears twice at the far left of `map_pano_MT2…`.
- Versions: PrimeScroll11's four videos show build label **v1.0.22** (5–12 Nov 2025); CIKAL RMDN's two videos show **v2.0.3** (12 and 26 Nov 2026); Steam community screenshots dated 22 Nov 2025 – 18 Jul 2026 fall between v1.1.33 (13 Nov 2025) and v2.0 (29 Sep 2026), so I label them "v1.1.33" (the label itself is not visible in them).
- Video sources: [EP1](https://www.youtube.com/watch?v=MMiTAxFV3bs), [EP2](https://www.youtube.com/watch?v=sTIbCQ9iU_U), [EP3](https://www.youtube.com/watch?v=H1x5DrrKct8), [EP4](https://www.youtube.com/watch?v=Z9Jh4mVoGjs) (PrimeScroll11, v1.0.22); [C1](https://www.youtube.com/watch?v=63IPJ11KpKI), [C2](https://www.youtube.com/watch?v=kryyDut1Daw) (CIKAL RMDN, v2.0.3).
- Map sizes are given in 1080p screen pixels and in screens (1 screen = 1920×1080). Positions are % of panorama width / height.
- ASCII sketches are **schematic** (roughly 1 character column ≈ 4 % of map width): `E` entrance, `B` base, `= | / \ +` road, `o` build spot with a tower in the source run, `.` empty scaffold, `~` water, `#` wall block / pit. Spot positions in sketches are approximate; the count in the schema is the authoritative number.

## 1. The full list of levels in order: names, biome/plane, how they unlock, number of waves, the Enemy Health / Enemy Damage modifier of each, base health, starting gold

### Takeaway
The campaign is strictly linear: 13 levels in three regions at launch (Middle Lands 5, Everlasting Summer 5, Mines of Tharon 3) plus a fourth region, Hellfire Depths, with three maps since v2.0. Wave counts restart in every region (5/7/9/10/11, 5/7/8/9/10, 5/7/9), while the "% increased Enemy Health / Damage" line climbs monotonically from nothing on level 1 to +2400 % / +1200 % on level 13 at launch (+3600 % / +1200 % in v1.1.33) and +4500 % / +1000 % in Hellfire Depths. Base health and starting gold are not level properties; they come from meta-upgrades.

### Cited Findings

**Regions and names**
- Level names as shown by the in-game selector: "MIDDLE LANDS 5", "EVERLASTING SUMMER 1/2/3/5", "MINES OF THARON 1"; the selector is two arrow pairs (region, "LEVEL n") plus PLAY — [EP4 at 39:35–40:11](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=2375s) (`map_yt_choose_map_dialogs_v1022_Z9Jh4mVoGjs.jpg`); store screenshot of the upgrades screen with selector "EVERLASTING SUMMER 2" — [store screenshot](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2482250/98f3f0e9c06119e17365738810c73584436e6a75/ss_98f3f0e9c06119e17365738810c73584436e6a75.1920x1080.jpg) (`map_store_upgrades_level_selector.jpg`).
- Players describe the structure as "13 maps across 3 areas", "5/5/3", "13 Level auf 3 Ebenen"; one Russian review says 15 levels (conflict; the videos show 13) — [Steam reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all) (recommendation ids 208386888, 208457279, 208223625, 208456284).
- v2.0 (29 Sep 2026): "Added Hellfire Depths, a new region featuring three new maps, new enemies, and a new final boss: Fire Lord Malgaros." — [patch notes v2.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1844751498232983). Names/numbers of the individual Hellfire maps: not found.
- In Nov 2025 the developer had planned differently: "I will add 2 more levels to Mines of Tharon, new towers and relics in the first content update and next updates after that will include entirely new zones with unique monsters." — [forum, developer Strider_GG, 6 Nov 2025](https://steamcommunity.com/app/2482250/discussions/0/671726025354340124/).

**Unlocking**
- Linear: each VICTORY dialog prints "Level N Unlocked!" (ML1→2 … ML5→"Level 6", ES5→"Level 11", MT2→13; nothing after MT3) — [EP1 13:24](https://www.youtube.com/watch?v=MMiTAxFV3bs&t=804s), [EP2 51:20](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=3080s), [EP3 55:38](https://www.youtube.com/watch?v=H1x5DrrKct8&t=3338s), [EP4 13:51](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=831s) (`map_yt_victory_dialogs_*.jpg`); also "Level 6 Unlocked!" / "Level 10 Unlocked!" / "Level 11 Unlocked!" in [community screenshot ML5](https://steamcommunity.com/sharedfiles/filedetails/?id=3767276845), [ES4](https://steamcommunity.com/sharedfiles/filedetails/?id=3610465781), [ES5](https://steamcommunity.com/sharedfiles/filedetails/?id=3767277354).
- Region lock text (v2.0.3): "Complete Middle Lands level 5 to unlock Everlasting Summer", PLAY greyed — [C1 at 0:31](https://www.youtube.com/watch?v=63IPJ11KpKI&t=31s) (`map_yt_63IPJ11KpKI_0h00m31s_choose_map_locked_v203.jpg`).
- Beating MT3 unlocks Endless Mode on every map: "You've defeated ancient dragon Draeg'Thar, Kazad's Bane! You have unlocked the endless mode for every map." — [community screenshot, 18 Jul 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3767278219) (`map_steam_3767278219_MT3_victory_v1133.jpg`); "It allows you to replay all levels with scaling difficulty. Each map tracks your record wave" — [patch notes v1.1.31](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1815580768278125).
- Achievement funnel (27 Dec 2026): "Reach the Everlasting Summer" 70.4 %, "Reach the Mines of Tharon" 27.9 %, "Take their treasure!" 20.2 % — [Steam API](https://api.steampowered.com/ISteamUserStats/GetGlobalAchievementPercentagesForApp/v2/?gameid=2482250&format=json), descriptions from [achievements page](https://steamcommunity.com/stats/2482250/achievements?l=english).

**Waves and modifier per level** ("H / D" = "% increased Enemy Health / % increased Enemy Damage"; "—" = not found)

| # | Level | Waves | v1.0.22 (Nov 2025) | "v1.1.33" (Nov 2025 – Jul 2026) | v2.0.3 (Nov 2026) |
|---|---|---|---|---|---|
| 1 | ML1 | 5 | no line | — | no line (waves 2–4) |
| 2 | ML2 | 7 | 175 / none (waves 6–7; early waves not sampled) | — | 75 / none (waves 0–2), 175 / none (waves 3–7) |
| 3 | ML3 | 9 | 200 / 100 (waves 1–4), 300 / 200 (waves 8–9) | 300 / 200 at wave 5/9 | 200 / 100 (waves 1–4), 300 / 200 (waves 5–9) |
| 4 | ML4 | 10 | 450 / 300 (all waves) | 550 / 300 at wave 10/10 | 450 / 300 (0–4), 500 / 300 (5–8), 550 / 300 (9–10) |
| 5 | ML5 | 11 | 650 / 400 (all waves) | 900 / 400 at wave 11/11 | 700 / 400 (0–4), 800 / 400 (5–8), 900 / 400 (9–11) |
| 6 | ES1 | 5 | 900 / 500 | — | 600 / 400 (1–3), 800 / 500 (4–5) |
| 7 | ES2 | 7 | 1100 / 600 | — | 700 / 500 (0–5), 1000 / 600 (wave 6; wave 7 not sampled) |
| 8 | ES3 | 8 | 1300 / 700 | — | — |
| 9 | ES4 | 9 | 1500 / 800 | 1600 / 800 at wave 9/9 | — |
| 10 | ES5 | 10 | 1700 / 900 | 2200 / 900 at wave 10/10 | — |
| 11 | MT1 | 5 | 1900 / 1000 | — | — |
| 12 | MT2 | 7 | 2100 / 1100 | — | — |
| 13 | MT3 | 9 | 2400 / 1200 | 3600 / 1200 at wave 9/9 | — |
| ? | HD (one map) | 9 | n/a | n/a | 4500 / 1000 at wave 2/9 (v2.0.x store screenshot) |

- v1.0.22 column: HUD strips cut from [EP1](https://www.youtube.com/watch?v=MMiTAxFV3bs), [EP2](https://www.youtube.com/watch?v=sTIbCQ9iU_U), [EP3](https://www.youtube.com/watch?v=H1x5DrrKct8), [EP4](https://www.youtube.com/watch?v=Z9Jh4mVoGjs) (`map_yt_hud_modifiers_v1022_ML1-ML5.jpg`, `…_ES1-ES3.jpg`, `…_ES4-ES5.jpg`, `…_MT1-MT3.jpg`; tile labels are seconds from video start).
- "v1.1.33" column: [ML3, 17 Jul 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3766742736), [ML4, 17 Jul 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3766743020), [ML5, 18 Jul 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3767276845), [ES4, 22 Nov 2025](https://steamcommunity.com/sharedfiles/filedetails/?id=3610465781), [ES5, 18 Jul 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3767277354), [MT3, 18 Jul 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3767278219) (`map_steam_*` files).
- v2.0.3 column: HUD strips from [C1](https://www.youtube.com/watch?v=63IPJ11KpKI) (ML1–ML3) and [C2](https://www.youtube.com/watch?v=kryyDut1Daw) (ML4, ML5, ES1, ES2) (`map_yt_hud_modifiers_v203_ML1-ML3.jpg`, `…_ML4-ML5.jpg`, `…_ES1-ES2.jpg`).
- Store screenshots agree: ES3 wave 5/8 = 1300 / 700 — [store](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2482250/53e8e63a5cd56eddcfa172fce4d6848f5b89f56f/ss_53e8e63a5cd56eddcfa172fce4d6848f5b89f56f.1920x1080.jpg); ES5 wave 10/10 = 1700 / 900 — [store](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2482250/2f3abbf7f63944a2aa7bf0cc7dfea2a4fe342333/ss_2f3abbf7f63944a2aa7bf0cc7dfea2a4fe342333.1920x1080.jpg), [community screenshot at launch, 1 Nov 2025](https://steamcommunity.com/sharedfiles/filedetails/?id=3597813852); Hellfire map wave 2/9 = 4500 / 1000 — [store](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2482250/a50a368dd919021e35a5cf22e0d46b2ff2cbad60/ss_a50a368dd919021e35a5cf22e0d46b2ff2cbad60.1920x1080.jpg).
- Wave counts are identical in v1.0.22 and v2.0.3 for ML1–ES2 — [C1](https://www.youtube.com/watch?v=63IPJ11KpKI), [C2](https://www.youtube.com/watch?v=kryyDut1Daw).

**Base health and starting gold (meta-progression, not level data)**
- Same player, rising with upgrades: ML1 base 50 / gold 35; ML2 70 / 35; ML5 240 / 135; ES2 500 / 235; ES5 base 1100; MT1–MT3 base 1450, gold 235 — [EP1 0:50](https://www.youtube.com/watch?v=MMiTAxFV3bs&t=50s), [EP2 35:32](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=2132s), [EP3](https://www.youtube.com/watch?v=H1x5DrrKct8), [EP4 7:02](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=422s).
- Other saves: base 190 on ML4, 1090 on ES4, 1000 on MT3, 1450 on the Hellfire map — [ML4](https://steamcommunity.com/sharedfiles/filedetails/?id=3766743020), [ES4](https://steamcommunity.com/sharedfiles/filedetails/?id=3610465781), [MT3](https://steamcommunity.com/sharedfiles/filedetails/?id=3767277968), [store](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2482250/a50a368dd919021e35a5cf22e0d46b2ff2cbad60/ss_a50a368dd919021e35a5cf22e0d46b2ff2cbad60.1920x1080.jpg).

**Attempts a first-time player needed (v1.0.22)**
- ML1: four defeats (2:48, 5:23, 8:18, 11:08) before the win at 13:24; ML2: three defeats, win at 37:38; ML3: defeats at 43:09, 57:37 and EP2 9:49, win at EP2 20:17; every later level was won on the first recorded attempt — [EP1](https://www.youtube.com/watch?v=MMiTAxFV3bs), [EP2](https://www.youtube.com/watch?v=sTIbCQ9iU_U), [EP3](https://www.youtube.com/watch?v=H1x5DrrKct8), [EP4](https://www.youtube.com/watch?v=Z9Jh4mVoGjs).

### Inferences
- Level 1 is tuned to be lost several times (4 defeats in the launch video); the loop is "lose, buy upgrades, retry", so wave counts and modifiers are paced against meta-progression rather than in-run skill.
- The wave count resets at the start of each region (5 waves) while the health modifier keeps rising: each region opens with a short, low-count map that works as a breather and a showcase for the new tileset.
- If "N % increased" is additive, health multipliers at launch run ×1, ×1.75–2.75, ×3–4, ×5.5, ×7.5, ×10, ×12, ×14, ×16, ×18, ×20, ×22, ×25; damage multipliers reach ×13.

### Gaps
- Names and order of the three Hellfire Depths maps, their wave counts (only one map: 9 waves) and unlock condition: not found.
- v2.0.3 modifier values for ES3–MT3 and the per-wave tiers in Hellfire Depths: not found (the only v2.0.3 series ends at ES2; no later episode exists on that channel).
- "v1.1.33" values for ML1, ML2, ES1–ES3, MT1, MT2: not sampled. A v1.1.33 series exists but was not analysed: [kakakyjla playlist](https://www.youtube.com/playlist?list=PLu1lyWL9-QuIssHCUIOHCtGriX8f4qDqw).
- ML2 early waves at v1.0.22 were not sampled (a launch review mentions "75% increased Enemy Health", which matches the v2.0.3 early-wave value — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all)).

## 2. For each level you can find an image of: entrances, road topology, road length, base position, build spots, terrain features, flying-unit routes

### Takeaway
Thirteen of the sixteen maps are documented with full panoramas; one Hellfire map is known from a single store screenshot; two Hellfire maps were not found. Maps grow from exactly one screen (ML1, ML2) to about 2.3 × 2.3 screens (ES5) and are scrolled with WASD / screen edges. Build spots are fixed scaffolds placed 1–2 tiles off the road, mostly inside bends and between parallel lanes; entrances are marked by a red "!" that is clamped to the screen edge when the spawn is off-screen.

### Cited Findings

**General map rules**
- Towers can be built only on preset foundations: tutorial text "Click on any of these foundations to build a tower" — [EP1 0:50](https://www.youtube.com/watch?v=MMiTAxFV3bs&t=50s) (`map_yt_MMiTAxFV3bs_0h00m50s_ML1_wave0.jpg`).
- Maps scroll: "the screen can be moved with WASD" — [forum, Miathan, 1 Nov 2025](https://steamcommunity.com/app/2482250/discussions/0/769678769228389986/); edge-of-screen scrolling exists and annoyed a player — [forum, Wyrd-Oh, 19 Nov 2025](https://steamcommunity.com/app/2482250/discussions/0/769678769228287790/?ctp=3); "I personally find the scrolling on the maps quite annoying" — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all) (rec 221961107).
- No next-wave preview: "Would be nice to have an indicator that shows what monsters are in the next wave" — [forum, Miathan](https://steamcommunity.com/app/2482250/discussions/0/769678769228389986/); "The only trouble I had was knowing which enemies came from which direction on the first 2 waves of a round" — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all) (rec 208528803).
- Waves are started manually (START WAVE); v2.0 added "Automatic wave start: Added a toggle beside Start Wave" — [patch notes v2.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1844751498232983).

---

#### ML1 — Middle Lands 1 (level 1)
- **Biome:** autumn forest, brown ground, yellow trees.
- **Source images:** `map_pano_ML1_yt_MMiTAxFV3bs.jpg` (composite of [EP1 11:40–13:12](https://www.youtube.com/watch?v=MMiTAxFV3bs&t=700s), v1.0.22, 5 Nov 2025); `map_yt_MMiTAxFV3bs_0h00m50s_ML1_wave0.jpg` ([EP1 0:50](https://www.youtube.com/watch?v=MMiTAxFV3bs&t=50s)).
- **Size:** 1926×1086 (1.0 × 1.0 screens, no scrolling).
- **Entrances:** 1, left edge, mid-height.
- **Road topology:** one straight horizontal lane, about 0.9 screen widths long.
- **Base:** right edge, centre.
- **Build spots:** 4.
- **Positions:** two above and two below the road, staggered at ≈40 %, 47 %, 63 %, 68 % of the width (which of them are above: see image).
- **Waves:** 5. **Modifier:** none (both versions).
- **Enemies / boss (v1.0.22 win):** Goblin 22, Bomber 9, Ogre Boss 1 (32 total) — [EP1 13:24](https://www.youtube.com/watch?v=MMiTAxFV3bs&t=804s) (`map_yt_victory_dialogs_ML1_ML2_ML3defeat_ML4.jpg`).
- **Towers placed:** 4 Archer Towers (all spots); damage Archer 2009, Lightning Strike spell 848 — same source.
- **Notes:** the boss appears on the very first level; a reviewer notes "2 bomb goblins on wave 3 that you can't possibly kill without upgrading" — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all).

```
+--------------------------+
|                          |
|          o       o       |
E==========================B
|            o        o    |
|                          |
+--------------------------+
```

#### ML2 — Middle Lands 2 (level 2)
- **Biome:** autumn forest.
- **Source images:** `map_pano_ML2_yt_MMiTAxFV3bs.jpg` ([EP1 32:40–37:28](https://www.youtube.com/watch?v=MMiTAxFV3bs&t=1960s), v1.0.22); `map_yt_MMiTAxFV3bs_0h14m45s_ML2_wave0.jpg`; `map_yt_MMiTAxFV3bs_0h37m10s_ML2_wave7.jpg`.
- **Size:** 1926×1086 (1 screen).
- **Entrances:** 1, left edge, mid-height.
- **Road topology:** one winding lane (S / loop): right → up → right along the top → down the right side → back left through the middle → down → base. About 3 screen widths of road on one screen.
- **Base:** bottom-left corner.
- **Build spots:** 7.
- **Positions:** mostly inside the bends, so one spot covers two road segments.
- **Waves:** 7. **Modifier:** 75 % health (waves 0–2), 175 % health (waves 3–7), no damage line (v2.0.3); 175 % at waves 6–7 in v1.0.22.
- **Enemies (v1.0.22 win):** Goblin 26, Thief 24, Bomber 122, Ogre Boss 2 (174) — [EP1 37:38](https://www.youtube.com/watch?v=MMiTAxFV3bs&t=2258s).
- **Towers placed:** all 7 built: Archer III ×3, Frost I ×2, Fire I, Cannon I; damage Lightning Strike 22172, Archer 17963, Frost 6675, Cannon 6363, Fire 3104 — same source.
- **Notes:** first appearance of Thief (fast unit).

```
+--------------------------+
|      +===============+   |
|      |   o      o    |   |
E======+     o         |   |
|   +==================+   |
|   |    o     o    o      |
| B=+       o              |
+--------------------------+
```

#### ML3 — Middle Lands 3 (level 3)
- **Biome:** autumn forest.
- **Source images:** `map_pano_ML3_yt_MMiTAxFV3bs.jpg` ([EP1 48:20–57:28](https://www.youtube.com/watch?v=MMiTAxFV3bs&t=2900s), v1.0.22); `map_yt_MMiTAxFV3bs_0h38m45s_ML3_wave0.jpg`; `map_yt_63IPJ11KpKI_0h53m00s_ML3_wave4_v203.jpg` ([C1 53:00](https://www.youtube.com/watch?v=63IPJ11KpKI&t=3180s), v2.0.3); `map_steam_3766742736_ML3_wave5_v1133.jpg` ([community screenshot, 17 Jul 2026, 2560×1440](https://steamcommunity.com/sharedfiles/filedetails/?id=3766742736)); store screenshot `map_store_autumn_winding_wave9of9.jpg` ([store](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2482250/724467f05cb3a38bbb302ca4b928cca2fc171ae2/ss_724467f05cb3a38bbb302ca4b928cca2fc171ae2.1920x1080.jpg), wave 9/9, no modifier line visible, version unknown).
- **Size:** 2277×1377 (1.19 × 1.28 screens).
- **Entrances:** 2 — top edge (≈58 % x) and right edge (≈50 % y); both "!" markers visible in the community screenshot.
- **Road topology:** two lanes that **merge**. Top lane: down, left along the upper part, down the left side, right along the lower-left. Right lane: straight left across the middle. Merge at ≈25–30 % x, 55–70 % y, then a shared final stretch down and right.
- **Base:** bottom, right of centre (≈70 % x, 72 % y).
- **Build spots:** 12 (11 towers + 1 foundation cut by the top edge in the community screenshot; 12 built in EP1).
- **Positions:** a row between the upper lane and the middle lane (covers both), spots inside the left bend, two at the merge, one below the final stretch, two near the right entrance.
- **Waves:** 9. **Modifier:** 200 / 100 (waves 1–4), 300 / 200 (waves 5–9).
- **Enemies (v1.0.22 win):** Goblin 56, Thief 66, Bomber 218, Bat rider 14, Ogre Boss 2, Ogre Lord 1 (357) — [EP2 20:17](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=1217s) (`map_yt_victory_dialog_ML3_sTIbCQ9iU_U_0h20m17s.jpg`).
- **Towers placed:** EP: Archers, Frost ×3, Warglaive ×4, Storm Monolith; damage Warglaive 67815, Lightning Strike 28379, Frost 28220, Archer 14826, Storm Monolith 9516. v2.0.3 run: ≈11 Archers + 1 Frost ([C1 53:00](https://www.youtube.com/watch?v=63IPJ11KpKI&t=3180s)). "v1.1.33" screenshot: 8 Archers, 1 Frost, 2 Warglaives.
- **Notes:** first second entrance, first flyer (Bat rider), first Ogre Lord. The launch player lost here three times.

```
+----------------E-----------+
|                |           |
|  +=============+   o       |
|  | o    o     o    o    o  |
|  |  o   +==================E
|  +======+ o  o             |
|         |                  |
|         +=========B        |
|              o             |
+----------------------------+
```

#### ML4 — Middle Lands 4 (level 4)
- **Biome:** autumn forest.
- **Source images:** `map_pano_ML4_yt_sTIbCQ9iU_U.jpg` ([EP2 23:00–32:12](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=1380s), v1.0.22, 8 Nov 2025); `map_yt_sTIbCQ9iU_U_0h32m30s_ML4_wave10.jpg`; `map_yt_ML4_waves_sTIbCQ9iU_U.jpg` (frames 24:00–30:00); `map_steam_3766743020_ML4_wave10_v1133.jpg` ([community screenshot, 17 Jul 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3766743020)).
- **Size:** 2670×1548 (1.39 × 1.43 screens).
- **Entrances:** 2 — left edge (≈52 % y) and bottom edge (≈43 % x).
- **Road topology:** looped grid with a **fork**. The left road runs right, climbs a left vertical to a top horizontal road; from the top road two descending lanes (lane 2 at ≈28→22 % x, lane 3 at ≈57→47 % x) drop to a bottom horizontal road that runs right and turns up to the base. The bottom entrance joins the bottom road at the lane-3 junction.
- **Base:** right-centre (≈78 % x, 54 % y).
- **Build spots:** ≥20 (20 counted, all built).
- **Positions:** in the cells of the grid, between parallel lanes; every spot covers two road segments.
- **Waves:** 10. **Modifier:** 450 / 300 flat at v1.0.22; 450 → 500 → 550 / 300 in v2.0.3.
- **Enemies (v1.0.22 win):** Goblin 54, Thief 71, Bomber 280, Bat rider 44, Ogre Boss 5, Ogre Lord 3 (457) — [EP2 32:39](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=1959s). Wave 10 ends with two Ogre Lords (armoured, axe; visible in the community screenshot with "ENEMIES LEFT: 2").
- **Towers placed:** EP: Warglaive ×9, Frost ×6, Storm Monolith ×3, Archer IV, Cannon II; damage Warglaive 98809, Frost 76695, Storm Monolith 74428. Community screenshot: Archer III–V on every visible spot plus one Warglaive I ("Archer towers OP!").
- **Notes:** frames show enemies both on the bottom road near lane 2 and on the top road / lane 3; which lane each wave uses was not verified.

```
+------------------------------+
|   +=====================+    |
|   |   o   o  |  o   o   |    |
|   | o    +===+ o    +===+    |
E===+  o   |  o   o   |  o     |
|      +===+    o     |     B  |
|      | o    o   o   | o   |  |
|      +==============+=====+  |
|          o     o    |  o     |
+---------------------E--------+
```

#### ML5 — Middle Lands 5 (level 5)
- **Biome:** autumn forest.
- **Source images:** `map_pano_ML5_yt_sTIbCQ9iU_U.jpg` ([EP2 35:34–51:10](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=2134s), v1.0.22; right third ghosted); ground truth for the right part: `map_yt_sTIbCQ9iU_U_0h35m32s_ML5_wave0.jpg` (wave 0/11, all scaffolds empty); `map_yt_sTIbCQ9iU_U_0h51m20s_ML5_victory.jpg`; `map_steam_3767276845_ML5_victory_v1133.jpg` ([community screenshot, 18 Jul 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3767276845)).
- **Size:** ≈3036×1764 (1.58 × 1.63 screens).
- **Entrances:** 1, lower-left edge.
- **Road topology:** single lane, the longest in the game: a short entry segment (right → up → right), then a **serpentine of 6 slanted lanes** (up, down, up, down, up, down) joined alternately at top and bottom, then a bottom connector running right and up to the base. Roughly 6–7 screen heights of road.
- **Base:** right-centre.
- **Build spots:** ≈30 (uncertain, 28–33: 22 scaffolds counted in the wave-0 frame of the right 1920 px, 6 towers further left, 2 above the frame, ≥1 hidden under the HUD).
- **Positions:** between neighbouring lanes of the serpentine, so nearly every spot reaches two lanes.
- **Waves:** 11. **Modifier:** 650 / 400 flat at v1.0.22; 700 → 800 → 900 / 400 in v2.0.3; 900 / 400 at wave 11 in "v1.1.33".
- **Enemies:** v1.0.22: Goblin 54, Thief 79, Bomber 315, Bat rider 58, Berserker 6, Ogre Boss 5, Ogre Lord 7 (524) — [EP2 51:20](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=3080s). "v1.1.33": Goblin 54, Thief 79, Bomber 301, Bat rider 60, Berserker 20, Ogre Boss 5, Ogre Lord 7 (526) — [community screenshot](https://steamcommunity.com/sharedfiles/filedetails/?id=3767276845).
- **Towers placed:** EP: only the left half near the entrance was built (Archer IV ×4, Warglaive III ×4, Frost ×4–5, Storm Monolith, Cannon); the right half near the base stayed empty scaffolds; damage Warglaive 217385, Frost 96821, Lightning Strike 81765, Archer 59995. Community run: Archer 472717 of ≈629 k total.
- **Notes:** first Berserker. Used as the farming level: "ran stage 5 of the prior level over and over for gems" — [forum, SwiftRedVox, 6 Jan 2026](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/?ctp=2).

```
+----------------------------------+
|      /\      /\      /\          |
|     /o \  o /  \ . /  \  .       |
|    /    \  /  o \  / .  \     .  |
|   / o    \/      \/      \       |
|  /  o    o    .     .     \    B |
| +     o                .   \   | |
E=+                           +==+ |
|                    .     .       |
+----------------------------------+
```

#### ES1 — Everlasting Summer 1 (level 6)
- **Biome:** teal grass, red-orange trees, river and waterfall.
- **Source image:** `map_pano_ES1_yt_sTIbCQ9iU_U.jpg` ([EP2 56:00–62:12](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=3360s), v1.0.22).
- **Size:** 2562×1341 (1.33 × 1.24 screens).
- **Entrances:** 1, right edge (lower right).
- **Road topology:** single Z-shaped lane: left, up-left diagonal, left across a land strip between a pond and the river, down, left to the base. A bridge below the road is decorative.
- **Base:** far left.
- **Build spots:** 9.
- **Positions:** along both sides of the lane; two closest to the base.
- **Waves:** 5. **Modifier:** 900 / 500 (v1.0.22); 600 / 400 → 800 / 500 (v2.0.3).
- **Enemies (v1.0.22 win):** Goblin 13, Thief 2, Bomber 30, Bat rider 19, Berserker 17, Ogre Lord 1 (82) — [EP2 1:02:24](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=3744s) (`map_yt_victory_dialogs_ES1_ES2_ES3_ES4.jpg`).
- **Towers placed:** 7 built (Frost ×3, Warglaive ×2, Shadowspire, Archer); the 2 scaffolds nearest the base stayed empty; damage Warglaive 33547, Frost 24841, Lightning Strike 23184, Archer 13237.
- **Notes:** a short "breather" map after ML5; "middle lands 3-5 were massively harder than eternal summer 1-2" — [forum, Palandus, 1 Nov 2025](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/).

```
+------------------------------+
| ~~~~~      ~~~~~~            |
|  ~~~   o  +=======\   o      |
|        .  |  o  ~~~\         |
| B=========+    ~~~~ \  o     |
|   .    o     ~~~~    \=======E
|            ~~~~   o     o    |
+------------------------------+
```

#### ES2 — Everlasting Summer 2 (level 7)
- **Biome:** Everlasting Summer; a cliff line across the map.
- **Source image:** `map_pano_ES2_yt_H1x5DrrKct8.jpg` ([EP3 5:00–11:12](https://www.youtube.com/watch?v=H1x5DrrKct8&t=300s), v1.0.22, 10 Nov 2025).
- **Size:** 2250×1701 (1.17 × 1.58 screens).
- **Entrances:** 2 — left edge (≈66 % y) and right edge (≈80 % y).
- **Road topology:** two lanes **merge early**: both climb to a short horizontal connector in the lower middle, then one shared lane goes up through a gap in the cliff line (choke point) and right along the top.
- **Base:** top-right.
- **Build spots:** 14.
- **Positions:** around the lower merge, at the cliff gap, along the shared top lane.
- **Waves:** 7. **Modifier:** 1100 / 600 (v1.0.22); 700 / 500 → 1000 / 600 (v2.0.3).
- **Enemies (v1.0.22 win):** Goblin 30, Thief 26, Bomber 52, Bat rider 38, Berserker 31, Ogre Lord 2 (179) — [EP3 11:43](https://www.youtube.com/watch?v=H1x5DrrKct8&t=703s).
- **Towers placed:** 10 built (Arcane Prism III, Archer II, Frost ×4, Shadowspire ×2, Warglaive ×2); the 4 empty scaffolds are all on the final shared lane near the base; damage Warglaive 89043, Frost 87331, Lightning Strike 22729, Arcane Prism 14320, Archer 13297.

```
+--------------------------+
|        .    .     .   B  |
|      +================+  |
|   o  |   .               |
|######| |###############  |
|   o  | o                 |
|      |   o    o          |
E==+ o +====+ o            |
|  +========+====+   o     |
|    o     o     +=========E
+--------------------------+
```

#### ES3 — Everlasting Summer 3 (level 8)
- **Biome:** Everlasting Summer; river through the middle with two bridges.
- **Source images:** `map_pano_ES3_yt_H1x5DrrKct8.jpg` ([EP3 13:30–21:25](https://www.youtube.com/watch?v=H1x5DrrKct8&t=810s), v1.0.22); store screenshot `map_store_teal_river_two_lanes_wave5of8.jpg` ([store](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2482250/53e8e63a5cd56eddcfa172fce4d6848f5b89f56f/ss_53e8e63a5cd56eddcfa172fce4d6848f5b89f56f.1920x1080.jpg), wave 5/8, 1300 / 700).
- **Size:** 2886×1515 (1.50 × 1.40 screens).
- **Entrances:** 2 — left edge (upper lane, ≈43 % y) and bottom-left edge (lower lane).
- **Road topology:** two roughly parallel lanes cross the river (the upper lane above, the lower lane between the bridges), **merge right of centre**; the shared lane runs right and then up.
- **Base:** top-right.
- **Build spots:** 17.
- **Positions:** between the two lanes before the merge, at the bridges, along the shared lane.
- **Waves:** 8. **Modifier:** 1300 / 700 (v1.0.22 and store screenshot).
- **Enemies (v1.0.22 win):** Goblin 41, Thief 33, Bomber 62, Bat rider 55, Berserker 47, Ogre Lord 1, Mad Mushroom 1 (240) — [EP3 21:38](https://www.youtube.com/watch?v=H1x5DrrKct8&t=1298s).
- **Towers placed:** 14 built (Warglaive ×5, Frost ×5, Shadowspire ×3, Archer); 3 empty near the base; damage Warglaive 182490, Frost 74488, Lightning Strike 27013 (Shadowspire is missing from the list: known bug, see section 4).
- **Notes:** first Mad Mushroom (slow, very tanky boss).

```
+----------------------------------+
|                   ~~         . B |
|     o    o       ~~   o   .   |  |
E================~~=====+    .  |  |
|   o    o      ~~  o   | o     |  |
|      o       ~~       +=======+  |
|  +==========~~========+  o       |
|  | o   o   ~~    o                |
+--E-------------------------------+
```

#### ES4 — Everlasting Summer 4 (level 9)
- **Biome:** Everlasting Summer; river, two bridges, temple ruins and statues beside the base.
- **Source images:** `map_pano_ES4_yt_H1x5DrrKct8.jpg` ([EP3 24:30–33:12](https://www.youtube.com/watch?v=H1x5DrrKct8&t=1470s), v1.0.22); `map_steam_3610465781_ES4_victory_v1133.jpg` ([community screenshot, 22 Nov 2025](https://steamcommunity.com/sharedfiles/filedetails/?id=3610465781)).
- **Size:** 3639×1620 (1.90 × 1.50 screens).
- **Entrances:** 3 — top edge at the right (≈89 % x), right edge (≈56 % y), bottom-left edge.
- **Road topology:** three lanes, **base attacked from two sides**. The top-right and right lanes cross the river and merge just right of the base; the bottom-left lane reaches the base from below.
- **Base:** centre-left.
- **Build spots:** 25.
- **Positions:** a cluster around the base and the right-hand merge, spots along each of the three lanes, several far upstream near the right entrances.
- **Waves:** 9. **Modifier:** 1500 / 800 (v1.0.22); 1600 / 800 ("v1.1.33").
- **Enemies:** v1.0.22: Goblin 40, Thief 57, Bomber 112, Bat rider 116, Berserker 134, Ogre Boss 2, Ogre Lord 1, Mad Mushroom 3, Aeronaut 21 (486) — [EP3 33:34](https://www.youtube.com/watch?v=H1x5DrrKct8&t=2014s); "v1.1.33": nearly identical (Thief 56, Bat rider 113; 482) — [community screenshot](https://steamcommunity.com/sharedfiles/filedetails/?id=3610465781).
- **Towers placed:** EP: 19 built, 6 empty (mostly upstream near the top-right / right entrances, one at bottom-left); Warglaive 609277 (≈81 % of damage), Frost 114524. Community run: Cannon 465714, Scorched Ground 204972, Frost 133794, Arcane Prism 128147, Fire 76172.
- **Notes:** the difficulty wall of the launch version. "you have three paths of enemies that come at you. All three paths come at you starting on first wave, so unlike other levels, you can't prioritize any one specific path at a time. Each wave they have flyers, goblin bombs, ogres, and fast gremlins … The bottom path has a boss come up it [wave 4]" — [forum, Palandus, 2 Nov 2025](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/); "the second shroom from the left line (probably the 7th wave)" — [forum, KOTT, 8 Nov 2025](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/). First Aeronaut (flying).

```
+----------------------------------------E---+
|        o     o          ~~       .     |   |
|   o  +===============~~~==========+====+   |
|      |  o    o      ~~    o   .   |    .   |
|   o  B=============~~=============+========E
|      |   o    o   ~~   o      .            |
|   o  |  o        ~~                        |
| .  +=+     o                               |
+----E---------------------------------------+
```

#### ES5 — Everlasting Summer 5 (level 10)
- **Biome:** Everlasting Summer; ponds and river arms on both sides, statues.
- **Source images:** `map_pano_ES5_yt_H1x5DrrKct8.jpg` ([EP3 44:30–55:25](https://www.youtube.com/watch?v=H1x5DrrKct8&t=2670s), v1.0.22); `map_yt_ES5_flyers_and_spawn_markers_H1x5DrrKct8.jpg` (EP3 at 2841 s, 3128 s, 3240 s, 3291 s); `map_store_teal_three_roads_wave10of10.jpg` ([store](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2482250/2f3abbf7f63944a2aa7bf0cc7dfea2a4fe342333/ss_2f3abbf7f63944a2aa7bf0cc7dfea2a4fe342333.1920x1080.jpg)); `map_steam_3597813852_ES5_wave9_launch.jpg` ([community screenshot, 1 Nov 2025](https://steamcommunity.com/sharedfiles/filedetails/?id=3597813852)); `map_steam_3767277354_ES5_victory_v1133.jpg` ([18 Jul 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3767277354)).
- **Size:** 4323×2493 (2.25 × 2.31 screens) — the largest map.
- **Entrances:** 4 — upper-left and lower-left on the left edge, upper-right and lower-right on the right edge (the upper-left start lies in a corner the video never shows; inferred from the mirror symmetry).
- **Road topology:** mirror-symmetric **"W" over an "X"**. The upper roads pass the ponds, run down the outer diagonals and climb the inner diagonals to the base. The lower roads cross between river segments, go down and inward, cross in an X in the lower centre and join the inner diagonals. Everything converges on two inner diagonals that meet at the base.
- **Base:** top-centre.
- **Build spots:** ≈35 (uncertain; ≈23 built + ≈12 empty in EP3; 19 spots are visible on the single central screen of the launch screenshot: 9 towers + 10 scaffolds).
- **Positions:** dense in the central W / X (between outer and inner diagonals, inside the X), sparse along the outer side roads.
- **Waves:** 10. **Modifier:** 1700 / 900 (v1.0.22); 2200 / 900 ("v1.1.33").
- **Enemies:** Goblin 72, Thief 55, Bomber 127–128, Bat rider 177, Berserker 190, Ogre Lord 2, Mad Mushroom 2, Aeronaut 96, Zeppelin 6 (727–728) in both versions — [EP3 55:38](https://www.youtube.com/watch?v=H1x5DrrKct8&t=3338s), [community screenshot](https://steamcommunity.com/sharedfiles/filedetails/?id=3767277354). "wave 5 has two [goblin blimps]" — [forum, bramsten, 12 May 2026](https://steamcommunity.com/app/2482250/discussions/0/832746626412077078/).
- **Flying routes:** flyers leave the roads: an Aeronaut over the river at wave 3/10 and a Zeppelin above the pond north of the upper-right road at wave 10/10 — [EP3 at 47:21 and 54:51](https://www.youtube.com/watch?v=H1x5DrrKct8&t=2841s).
- **Towers placed:** EP: towers cluster along the central W / X (Arcane Prism / Storm Monolith ×3 near the base, Shadowspire, Frost ×8+, Warglaive ×4, Fire ×4, Archer, Poison IV); empties on the outer roads near the entrances. Launch screenshot: Archer V ×2, Frost III ×4, Shadowspire V in the exact centre, Arcane Prism V at the apex. July 2026 run: Archer 1235848 + Warglaive 746243 of ≈2.17 M.
- **Notes:** first Zeppelin (flying boss); stuck point for many players (section 6).

```
+------------------------------------------------+
|~~~~               .  B  .                 ~~~~ |
E====\  ~~      .    / \     .       ~~   /=====E
|     \   .  o     / o o \     o   .     /       |
|  .   \   o      /  o o  \       o     /   .    |
|~~     \  o     / o  o  o \     o     /      ~~ |
E==\ ~~  \======/===\   /===\=========/  ~~  /===E
|   \   .      o     \ /     o      .       /    |
|    \      o        / \        o          /     |
|     \=============/   \=================/      |
+------------------------------------------------+
```

#### MT1 — Mines of Tharon 1 (level 11)
- **Biome:** dungeon / mine: stone floor, walled blocks, pits, bridges.
- **Source images:** `map_yt_Z9Jh4mVoGjs_0h05m41s_MT1_left_wave5.jpg` (left part, camera x≈0) and `map_yt_Z9Jh4mVoGjs_0h01m43s_MT1_right_wave1.jpg` (right part, camera x≈875 px) — [EP4 1:43 and 5:41](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=103s), v1.0.22, 12 Nov 2025; `map_pano_MT1_yt_Z9Jh4mVoGjs.jpg` (right half misregistered — use the two frames).
- **Size:** ≈2800×1275 (≈1.46 × 1.18 screens).
- **Entrances:** 2–3 (uncertain): a corridor from the top edge at the top-left and one or two roads from the left edge.
- **Road topology:** two lanes pass above and below a walled block, **merge**, and cross a **single stone bridge** over a pit to the right platform.
- **Base:** far right, on the platform.
- **Build spots:** ≥10 (uncertain): 8 on the left part, the rest on the right platform.
- **Positions:** around the walled block on the left; a few on the platform between bridge and base.
- **Waves:** 5. **Modifier:** 1900 / 1000 (v1.0.22).
- **Enemies (v1.0.22 win):** Goblin 2, Thief 1, Bomber 21, Bat rider 26, Berserker 20, Ogre Lord 2, Mad Mushroom 2, Aeronaut 7, Zeppelin 1 (82) — [EP4 6:00](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=360s) (`map_yt_victory_dialogs_ES5_MT1_MT2_MT3.jpg`).
- **Towers placed:** left part 8 towers (Frost ×4, Cannon ×2, Shadowspire, +1), right platform Frost, Archer, Arcane Prism near the base; damage Cannon 100548, Frost 100050, Archer 22133.
- **Notes:** few enemies but boss-heavy: "The second wave has one of those big mushroom guys and I can't get close to killing him" — [forum, AreYouStillThere, 14 Nov 2025](https://steamcommunity.com/app/2482250/discussions/0/684111558794827382/); developer: "I will probably move the Mad Mushroom from wave 2 to a later wave, since multiple players reported having issues with that level" — same thread; "Only one level feels like a hard damage check (mines 1)" — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all) (rec 218665230); Patch 2.0.3: "Changed the spawning pattern of bosses on all waves in Mines of Tharon map #1 to create a more balanced difficulty curve" — [patch notes 2.0.3](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1845383656387846).

```
+---E--------------------------------+
|   |   ########      #####          |
|   +===========+  o  #####   o      |
| o   o ####### |     #####          |
E====+  #######o+=====[bridge]====B  |
|  o |  ####### |     #####  o   o   |
|    +==========+  o  #####          |
+------------------------------------+
```

#### MT2 — Mines of Tharon 2 (level 12)
- **Biome:** dungeon.
- **Source images:** `map_pano_MT2_yt_Z9Jh4mVoGjs.jpg` ([EP4 7:00–13:42](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=420s), v1.0.22; the base is duplicated at the far left of the composite, the real one is the lower-left one); `map_yt_Z9Jh4mVoGjs_0h07m02s_MT2_wave0.jpg`; `map_yt_MT2_frames_Z9Jh4mVoGjs.jpg` (7:02–13:30).
- **Size:** 3219×1848 (1.68 × 1.71 screens).
- **Entrances:** 2, both on the right edge (upper corridor and lower corridor; "!" markers at [EP4 7:30](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=450s)).
- **Road topology:** two long parallel corridors with **two cross-links**: the upper corridor runs the full width; a left and a middle vertical connector cross the pit down to the lower area; the lower corridor runs left past a cross-shaped wall block.
- **Base:** far left, bottom.
- **Build spots:** ≥21 (9 along the upper corridor: 3 above, 6 below; 12 in the lower area).
- **Positions:** lining the upper corridor, around the wall block and the connectors in the lower area.
- **Waves:** 7. **Modifier:** 2100 / 1100 (v1.0.22).
- **Enemies (v1.0.22 win):** Bomber 51, Bat rider 39, Berserker 36, Ogre Lord 1, Mad Mushroom 1, Zeppelin 2 (130) — [EP4 13:51](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=831s). The final wave shows a large dark-blue beast whose name was not confirmed.
- **Towers placed:** 19–20 built (Storm Monolith ×5, Frost ×5, Poison ×3, Warglaive ×3, Shadowspire, Archer); damage Storm Monolith 128649, Warglaive 107816, Frost 65046.
- **Notes:** Goblins and Thieves no longer appear. Which connector each wave takes was not verified.

```
+--------------------------------------+
|        o          o          o       |
| +====================================E
| |  o   o   o  |   o    o    o        |
| |#############|###################   |
| |      o      |      ##              |
| |  o      o   |  o ######  o         |
| B=============+======##==============E
|    o    o       o         o    o     |
+--------------------------------------+
```

#### MT3 — Mines of Tharon 3 (level 13, launch finale)
- **Biome:** dungeon.
- **Source images:** `map_pano_MT3_yt_Z9Jh4mVoGjs.jpg` ([EP4 15:30–29:12](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=930s), v1.0.22); `map_steam_3767277968_MT3_dragon_v1133.jpg` ([community screenshot "Bzzt!", 18 Jul 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3767277968)); `map_steam_3767278219_MT3_victory_v1133.jpg` ([18 Jul 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3767278219)).
- **Size:** 3324×2736 (1.73 × ≈2.2–2.5 screens).
- **Entrances:** 4 — two corridors from the top edge joining the top of the ring, two from the left edge crossing bridges over a pit to the left side of the ring.
- **Road topology:** **base in the middle of a ring**: a 2×2 grid of walled blocks, a rectangular ring road around them and a cross through the middle; enemies can reach the base along any arm of the cross.
- **Base:** exact centre of the map (the only centre-base map at launch).
- **Build spots:** ≥25 (25 counted, all built).
- **Positions:** four hugging the base, the rest on the ring corners and along the cross arms.
- **Waves:** 9. **Modifier:** 2400 / 1200 (v1.0.22); 3600 / 1200 ("v1.1.33").
- **Enemies:** Bomber 112, Bat rider 169, Berserker 186, Ogre Lord 2, Mad Mushroom 2, Aeronaut 96, Zeppelin 6, plus the Dragon on wave 9/9 (573–574). The Dragon is a row in the July 2026 table but missing in v1.0.22 — [EP4 29:37](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=1777s), [community screenshot](https://steamcommunity.com/sharedfiles/filedetails/?id=3767278219).
- **Flying routes:** the Dragon flies in over the walls on the last wave and is fought in the corridor below the base — [EP4 ≈29:14](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=1754s), [community screenshot](https://steamcommunity.com/sharedfiles/filedetails/?id=3767277968).
- **Towers placed:** EP: all 25 (4 Arcane Prisms around the base, Shadowspire ×6, Frost ×6, Warglaive ×4, Archer ×5); damage Frost 492858, Warglaive 421253, Archer 261612. July 2026 run: ≈6 Arcane Prisms, Archer ×3, Frost ×3, Warglaive.
- **Notes:** the enemy mix equals ES5 minus Goblins / Thieves plus the Dragon.

```
+----------E-----------E-----------+
|          |           |           |
|  o  +====+=====+=====+====+  o   |
|     | ######## | ######## |      |
E=[br]+ ######## o ######## + o    |
|     | ########o|o######## |      |
|  o  +=========o B o=======+  o   |
|     | ########o|o######## |      |
E=[br]+ ######## o ######## + o    |
|     | ######## | ######## |      |
|  o  +==========+==========+  o   |
+----------------------------------+
```

#### HD — Hellfire Depths, one map (number not found)
- **Biome:** lava field with dark rock and cobbled roads.
- **Source image:** `map_store_lava_spiral_wave2of9.jpg` ([store screenshot](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2482250/a50a368dd919021e35a5cf22e0d46b2ff2cbad60/ss_a50a368dd919021e35a5cf22e0d46b2ff2cbad60.1920x1080.jpg), v2.0.x, added with the Sep 2026 update). One screen only; the map is larger than the screen.
- **Entrances:** at least 1 (a road enters from the top at right-centre); a top lane and a left outer lane are also visible — second entrance or the same spiral: not determinable.
- **Road topology:** the road runs down a right lane and wraps around the base in an **inward spiral**.
- **Base:** centre-left of the visible screen.
- **Build spots:** 15 on the visible screen (7 towers + 8 empty scaffolds); full-map count: not found.
- **Waves:** 9. **Modifier:** 4500 / 1000 at wave 2/9. Base health 1450, gold 1058.
- **Enemies / boss:** tree-golem-like enemies and a teal imp are visible; names not found. Region boss: Fire Lord Malgaros — [patch notes v2.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1844751498232983).
- **Towers placed:** only new v2.0 towers and Arcane Prisms (likely Lightning ×3, Arcane Prism ×2, Meteor, Frost Tornado — identification by appearance is an inference).

```
(visible screen only)
+--------------------E-------+
|  +==============+  |   .   |
|  |  .   o    .  |  | o     |
|  |  +=======+   |  |   .   |
|  |  | B  o  | o |  |       |
|  |  +==+    |   |  | o  .  |
|  | .   +====+ . |  |       |
|  +==============+==+  o .  |
+----------------------------+
```

#### HD maps 2 and 3
- Layout, name, waves, modifier: **not found**.

### Inferences
- Topology vocabulary used across 13 maps: straight lane (ML1), winding single lane (ML2, ML5, ES1), two-lane merge (ML3, ES2, ES3, MT1), grid with fork (ML4), corridor ladder (MT2), multi-side attack on the base (ES4), full convergence star (ES5), ring with central base (MT3), spiral (HD). No map has branching exits or more than one base.
- The designer's standard build-spot rule is "one spot serves two road segments" (inside bends, between parallel lanes). Spots that see a single segment appear only near entrances and near the base.
- Spot density stays near 7–8 spots per screen area on most maps (4 on 1.0 screens for ML1; 12 on 1.5; 20 on 2.0; 30 on 2.6; 35 on 5.2 for ES5), so the largest maps are comparatively sparse and force prioritising lanes.

### Gaps
- Two of three Hellfire Depths maps: not found. No YouTube footage of the region was found (searched 27 Dec 2026; all located videos predate 29 Sep 2026 except the two v2.0.3 videos, which stop at ES2), and the Steam screenshot hub's newest item is dated 18 Jul 2026 — [screenshot hub](https://steamcommunity.com/app/2482250/screenshots/?p=1&browsefilter=mostrecent).
- Exact enemy paths at forks (ML4, MT2) and which entrance is active on which wave: not verified.
- Uncertain counts: ML5 (28–33), ES5 (≈35), MT1 (≥10; 2 or 3 entrances), MT2 (≥21), MT3 (≥25), ML4 (≥20).
- Whether map layouts changed in v2.0: ML1–ES2 look identical in the v2.0.3 videos; ES3–MT3 were not re-checked.
- Tile / world-unit scale (tower range in tiles vs road spacing): not measured.

## 3. How do entrances, lanes, build-spot count, wave count and modifiers grow from the first level to the last? Which level introduces each new idea?

### Takeaway
Growth is a sawtooth, not a ramp: within each region entrances, spots, waves and enemy counts climb to a peak on the last map, and the next region restarts small while the health modifier keeps rising. One new idea is introduced roughly every level until level 10; the last region recombines existing enemies on new topologies.

### Cited Findings

| # | Level | Size (screens) | Entrances | Topology | Base | Spots | Waves | Enemies killed (v1.0.22) | Health mod (v1.0.22) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | ML1 | 1.0 × 1.0 | 1 | straight | right | 4 | 5 | 32 | none |
| 2 | ML2 | 1.0 × 1.0 | 1 | winding | bottom-left | 7 | 7 | 174 | 175 % |
| 3 | ML3 | 1.2 × 1.3 | 2 | merge | bottom | 12 | 9 | 357 | 200–300 % |
| 4 | ML4 | 1.4 × 1.4 | 2 | grid + fork | right | ≥20 | 10 | 457 | 450 % |
| 5 | ML5 | 1.6 × 1.6 | 1 | 6-lane serpentine | right | ≈30 | 11 | 524 | 650 % |
| 6 | ES1 | 1.3 × 1.2 | 1 | Z lane | left | 9 | 5 | 82 | 900 % |
| 7 | ES2 | 1.2 × 1.6 | 2 | early merge + choke | top-right | 14 | 7 | 179 | 1100 % |
| 8 | ES3 | 1.5 × 1.4 | 2 | parallel lanes, late merge | top-right | 17 | 8 | 240 | 1300 % |
| 9 | ES4 | 1.9 × 1.5 | 3 | base hit from two sides | centre-left | 25 | 9 | 486 | 1500 % |
| 10 | ES5 | 2.3 × 2.3 | 4 | symmetric W + X | top-centre | ≈35 | 10 | 728 | 1700 % |
| 11 | MT1 | 1.5 × 1.2 | 2–3 | merge + bridge | right | ≥10 | 5 | 82 | 1900 % |
| 12 | MT2 | 1.7 × 1.7 | 2 | two corridors + cross-links | bottom-left | ≥21 | 7 | 130 | 2100 % |
| 13 | MT3 | 1.7 × 2.2+ | 4 | ring, central base | centre | ≥25 | 9 | 573 | 2400 % |

- Sources for the table: panoramas and victory dialogs from [EP1](https://www.youtube.com/watch?v=MMiTAxFV3bs), [EP2](https://www.youtube.com/watch?v=sTIbCQ9iU_U), [EP3](https://www.youtube.com/watch?v=H1x5DrrKct8), [EP4](https://www.youtube.com/watch?v=Z9Jh4mVoGjs) (per-level timestamps in section 2).

**First appearances (from victory dialogs, v1.0.22)**
- Level 1: Goblin, Bomber, Ogre Boss (a boss on the first map) — [EP1 13:24](https://www.youtube.com/watch?v=MMiTAxFV3bs&t=804s).
- Level 2: Thief; first health modifier — [EP1 37:38](https://www.youtube.com/watch?v=MMiTAxFV3bs&t=2258s).
- Level 3: second entrance; first flyer (Bat rider); Ogre Lord; first damage modifier; first map larger than the screen — [EP2 20:17](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=1217s).
- Level 4: first fork / loop — [EP2 23:00](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=1380s).
- Level 5: Berserker — [EP2 51:20](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=3080s).
- Level 6: new biome, water — [EP2 56:00](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=3360s).
- Level 8: Mad Mushroom — [EP3 21:38](https://www.youtube.com/watch?v=H1x5DrrKct8&t=1298s).
- Level 9: third entrance, base attacked from two sides, Aeronaut (second flyer) — [EP3 33:34](https://www.youtube.com/watch?v=H1x5DrrKct8&t=2014s).
- Level 10: fourth entrance, Zeppelin (flying boss) — [EP3 55:38](https://www.youtube.com/watch?v=H1x5DrrKct8&t=3338s).
- Level 11: bridge choke point; boss on wave 2 — [EP4 6:00](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=360s), [forum](https://steamcommunity.com/app/2482250/discussions/0/684111558794827382/).
- Level 13: central base, Dragon — [EP4 29:37](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=1777s).
- Bestiary v1.0.22 lists Goblin, Thief, Bomber, Bat rider, Berserker, Ogre Boss, Ogre Lord, Mad Mushroom, Aeronaut, Zeppelin, plus greyed "Brawler" and "Warlock" — [EP4 41:08–41:31](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=2468s) (`map_yt_bestiary_list_v1022_Z9Jh4mVoGjs.jpg`).
- Bestiary stat blocks: Goblin HP 40, Damage 10, Armor 0 %, all resistances 0 %; Aeronaut HP 100, Damage 10, Armor 30 %, Fire 0 / Frost 50 / Nature 20 / Arcane 20 / Shadow 20 %; Mad Mushroom HP 1250, Damage 1500, Armor 20 %, Fire 20 / Frost 20 / Nature 60 / Arcane 40 / Shadow 40 %; Zeppelin HP 2000, Damage 3000, Armor 30 %, Fire 0 / Frost 50 / Nature 30 / Arcane 30 / Shadow 30 % — same source (`map_yt_bestiary_stats_v1022_Z9Jh4mVoGjs.jpg`).

**Player-reported difficulty curve**
- "middle lands 3-5 were massively harder than eternal summer 1-2, so it felt weird going from super hard to super easy" — [forum, Palandus](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/).
- "There is an odd jump in difficulty going from Everlasting Summer 3 to 4. Previous levels were too easy, in this one I cannot even survive 2 waves" — [forum, Superku, 8 Nov 2025](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/); "This stage is a brick wall" — [forum, SwiftRedVox, 6 Jan 2026](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/?ctp=2).
- "about half way through… You suddenly have to cover two paths and you can't afford to cover both effectively" — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all) (rec 233579017).

### Inferences
- The two player-reported walls coincide with topology steps, not with modifier steps: ML3 (first second entrance + first flyer) and ES4 (first three-sided attack with all lanes active from wave 1). The modifier rises by the same +200 % at ES3→ES4 as on the neighbouring steps.
- Region openers (ES1, MT1) have ≈80 enemies and 5 waves; MT1 compensates with bosses (2 Ogre Lords, 2 Mad Mushrooms, 1 Zeppelin among 82 enemies), which is why it reads as a "damage check".
- The total enemy mix barely diversifies after level 10: MT3 reuses ES5's counts almost number for number.

### Gaps
- Per-wave composition (which enemies in which wave, from which entrance) for any level: not found; only totals per run.
- Hellfire Depths' place in the curve beyond one data point (9 waves, +4500 % / +1000 %): not found.

## 4. Which build spots do players actually use and with which towers?

### Takeaway
Players fill every spot only on small maps and on the ring map; on large maps a third of the spots stay empty. Which spots stay empty depends on topology: on single-lane maps the spots near the base, on merge maps the spots after the merge, on multi-entrance maps the spots near the entrances. Tower choice differs completely between players on the same maps.

### Cited Findings
- Tower legend used for identification (build menu, v1.0.22): green conical roof = Archer Tower (20 gold); teal roof = Frost Tower; timber frame with blades = Warglaive Tower; dark stone with blue orb = Storm Monolith; blue crystal = Arcane Prism; gothic tower with purple orb and skull = Shadowspire; roofless stone = Cannon Tower; red roof = Fire Tower; green vial = Poison Tower — [EP1](https://www.youtube.com/watch?v=MMiTAxFV3bs), [EP2](https://www.youtube.com/watch?v=sTIbCQ9iU_U).
- All spots used: ML1 (4/4), ML2 (7/7), ML3 (12/12), ML4 (20/20), MT3 (25/25) — sources per level in section 2.
- Spots left empty (v1.0.22 winning runs): ML5 — the whole right half near the base; ES1 — 2 of 9, nearest the base; ES2 — 4 of 14, all on the shared lane near the base; ES3 — 3 of 17, near the base; ES4 — 6 of 25, mostly upstream at the top-right / right entrances; ES5 — ≈12 of ≈35, on the outer roads near the entrances — [EP2](https://www.youtube.com/watch?v=sTIbCQ9iU_U), [EP3](https://www.youtube.com/watch?v=H1x5DrrKct8).
- Launch-day ES5 screenshot of another player: 10 of 19 central spots empty; the towers sit between the outer and inner diagonals and one Shadowspire V in the geometric centre — [community screenshot](https://steamcommunity.com/sharedfiles/filedetails/?id=3597813852).
- MT3: Arcane Prisms (single-target ramping beam) are placed next to the base by both documented players — [EP4](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=930s), [community screenshot](https://steamcommunity.com/sharedfiles/filedetails/?id=3767277968).
- Players pick crossroads: "I build a frost, fire…, cannon(armor break), and poison(element debuff) at a cross roads for clean up. Usually waves don't even reach the crossroads." — [forum, jukinru, 3 Nov 2025](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/); "Did little groups of frost + fire + shadowflame and set everyone to 'target strongest'" (MT1) — [forum](https://steamcommunity.com/app/2482250/discussions/0/684111558794827382/).
- Dominant damage source per run, same maps, different players: ML5 — Warglaive 217385 ([EP2](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=3080s)) vs Archer 472717 ([screenshot](https://steamcommunity.com/sharedfiles/filedetails/?id=3767276845)); ES4 — Warglaive 609277 ([EP3](https://www.youtube.com/watch?v=H1x5DrrKct8&t=2014s)) vs Cannon 465714 + Scorched Ground 204972 ([screenshot](https://steamcommunity.com/sharedfiles/filedetails/?id=3610465781)); ES5 — Frost 113445 in the visible rows ([EP3](https://www.youtube.com/watch?v=H1x5DrrKct8&t=3338s)) vs Archer 1235848 + Warglaive 746243 ([screenshot](https://steamcommunity.com/sharedfiles/filedetails/?id=3767277354)); MT1 — Cannon 100548 + Frost 100050; MT2 — Storm Monolith 128649 + Warglaive 107816; MT3 — Frost 492858 + Warglaive 421253 + Archer 261612 ([EP4](https://www.youtube.com/watch?v=Z9Jh4mVoGjs)).
- The damage table omits Shadowspire: "Shadowspire is not present in the damage window at the end of a map" — [forum, Miathan, 1 Nov 2025](https://steamcommunity.com/app/2482250/discussions/0/769678769228389986/); "I used it on a couple of maps as the only tower… the damage screen was blank"; developer: "an old bug" — [forum, 19 Nov 2025](https://steamcommunity.com/app/2482250/discussions/0/769678769228287790/?ctp=3). This explains why the ES3 table lists three sources although three Shadowspires stand on the map.
- Default targeting was "closest", so players re-set every tower: "every time you build a tower you have to do 3 extra clicks to set it to 'first'" — [forum, Miathan](https://steamcommunity.com/app/2482250/discussions/0/769678769228389986/); v2.0 added a "Default Targeting Mode" — [patch notes v2.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1844751498232983).

### Inferences
- In-run gold is the binding constraint, not spot count, from ML5 onward: the player wins with half the map empty. Spots near the base act as an unused reserve, so their number does not affect difficulty.
- Players defend as far forward as one cluster can cover all lanes: at the entrance on single-lane maps, at the merge on merge maps, at the convergence near the base on star maps. A map with no shared stretch (ES4's bottom lane) is what breaks this habit.
- Because tower positions are fixed and plentiful, "where" is rarely a decision; "what to build first with limited gold" is.

### Gaps
- Tower placements by spot for v2.0.3 beyond ML3, and for any Hellfire map beyond one screenshot: not found.
- Order in which spots are filled during a run: not catalogued.

## 5. What determines the "% increased Enemy Health / Damage" line: the level, a chosen difficulty, or replay count? Is there a per-level difficulty selector?

### Takeaway
The line is fixed designer data per level and, on most levels in current builds, per wave tier. There is no difficulty selector and the value does not change with replays. It has been retuned by patches: later Middle Lands waves and the last levels were raised in v1.1.31, Everlasting Summer was lowered in v2.0. Endless Mode is the only player-chosen scaling.

### Cited Findings
- No difficulty choice: the CHOOSE MAP dialog has only region arrows, "LEVEL n" arrows and PLAY — [EP4 39:35–40:11](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=2375s); "It also does not have levels like easy, medium, hard etc." — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all) (rec 209480935). The end dialog offers only "GO AGAIN" and "UPGRADES" — [community screenshot](https://steamcommunity.com/sharedfiles/filedetails/?id=3767276845).
- Not replay-driven: ML3 shows 200 / 100 at wave 4/9 on two separate attempts of the same player — [EP1 around 43:00 and 53:00](https://www.youtube.com/watch?v=MMiTAxFV3bs&t=2580s) (`map_yt_hud_modifiers_v1022_ML1-ML5.jpg`).
- Changes inside a level by wave tier: ML2 75 → 175; ML3 200/100 → 300/200 at wave 5; ML4 450 → 500 (wave 5) → 550 (wave 9); ML5 700 → 800 → 900; ES1 600/400 → 800/500 (wave 4); ES2 700/500 → 1000/600 (wave 6) — [C1](https://www.youtube.com/watch?v=63IPJ11KpKI), [C2](https://www.youtube.com/watch?v=kryyDut1Daw). At v1.0.22 only ML2 and ML3 had tiers; ML4–MT3 were flat over the sampled waves — [EP2](https://www.youtube.com/watch?v=sTIbCQ9iU_U), [EP3](https://www.youtube.com/watch?v=H1x5DrrKct8), [EP4](https://www.youtube.com/watch?v=Z9Jh4mVoGjs).
- In v2.0.3 the line is visible already at wave 0; in v1.0.22 it appears only after the first wave starts — [C2](https://www.youtube.com/watch?v=kryyDut1Daw), [EP2 35:32](https://www.youtube.com/watch?v=sTIbCQ9iU_U&t=2132s).
- Patch history: v1.1.31 "The launch version of the game ended up being easier than intended", "Enemy HP increased in later levels.", "Enemy resistances increased slightly." — [v1.1.31](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1815580768278125); v1.1.33 "All enemies HP slightly reduced on Everlasting Summer 4 and 5.", "Zeppelin Hp reduced by 400" — [v1.1.33](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1816307528906533); v2.0 "Made the Everlasting Summer maps slightly easier." — [v2.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1844751498232983); developer, 30 Sep 2026: "after I added new towers and upgrades I made the Everlasting Summer maps easier, but didn't change Mines of Tharon maps" — [forum](https://steamcommunity.com/app/2482250/discussions/0/573801042469324392/).
- Observed effect of the patches on the final-wave value: ML5 650 → 900; ES5 1700 → 2200; MT3 2400 → 3600 (v1.0.22 → "v1.1.33"); ES1 900 → 600–800 and ES2 1100 → 700–1000 (v1.0.22 → v2.0.3) — table in section 1.
- Endless Mode: "replay all levels with scaling difficulty. Each map tracks your record wave" — [v1.1.31](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1815580768278125); its first waves are trivial ("You need to pass the initial waves that are not even a challenge") and speed-up is disabled there — [forum, Aryam, 5 Dec 2026](https://steamcommunity.com/app/2482250/discussions/0/769678769228287790/?ctp=4).

### Inferences
- The modifier is a per-level, per-wave-tier multiplier on a shared enemy stat table (Goblin 40 HP etc.), i.e. the game has one enemy roster and scales it by level instead of authoring stronger variants.
- Health grows about twice as fast as damage (+2400 % vs +1200 % at launch; +4500 % vs +1000 % in Hellfire), so later levels test damage output much more than base durability.
- The move from flat to 3-tier values in ML4 / ML5 softens the first waves (when the player has only starting gold) and hardens the last ones.

### Gaps
- The formula (additive vs multiplicative, interaction with armor / resistances): not found.
- How Endless Mode scales per wave: not found.
- Whether "Enemy Damage" affects anything besides damage to the base: not found.

## 6. Dominance: do the maps or enemy mixes force different tower choices, or does one setup work everywhere according to players?

### Takeaway
Maps and enemy mixes do not force variety. Players report finishing the whole campaign with one tower type or one pair, and different players name different "best" towers (Archer, Shadowspire, Warglaive + Frost, Storm Monolith), which shows the outcome is decided by where meta-upgrades were invested. The only map-level pressures that players actually feel are flyers (Warglaive cannot hit air), single very tanky bosses (Mad Mushroom, Zeppelin) and maps where lanes cannot be covered by one cluster (ES4). Resistances exist in the bestiary but are mostly uniform per enemy and are overridden by the health modifier.

### Cited Findings
- One tower is enough: "There are 9 tower types but can beat the whole game with just archer towers (half hour speedrun this way)… in game system encourages you focus one damage type anyway" (rec 208435418); "you can finish the entire campaign using basically one tower type — different damage and armor types barely matter. Enemy variety is low too" (rec 209397863); "After finding one combination of towers that deals with everything… the game seems essentially solved" (rec 209399460) — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all).
- A reviewer asked for exactly the missing counter-play: "Units with defend against damagetype (At the moment it makes more sense focus one dmg, and ad frost tower next to it - i did fire and ice, nothing else)" (rec 208122513) — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all).
- Shadowspire at launch: "One shadowspire tower with the relic that gives 300% range trivializes the game" — [forum, jukinru](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/); "Shadowspire basically kills everything before it even enters the map" — [forum, Renegade Raven](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/); "можно пройти одной этой башней всю игру" — [guide, 4 Nov 2025](https://steamcommunity.com/sharedfiles/filedetails/?id=3599453669). After the nerf: "The only viable strategy was an overpowered Shadowfire tower. The developer nerfed this tower… Now there is no viable strategies" — [forum, Palandus, 8 Nov 2025](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/).
- Contradicting "best tower" claims: "the only really powerful ones are the Archer Tower and the Ice Tower" — [forum, Nemo](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/); "Башня лучников… В лейте бесполезные" and "Монолит… самая имбанутая башня" — [guide, 5 Jan 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3639825100); "shadow/fire become OP and will carry you through pretty much the rest of the game" (rec 208457279) — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all); developer: "I've seen people find ways to make every tower overpowered" — [forum](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/).
- Observed winning builds: Warglaive + Frost through ML3–ES4 and MT3 ([EP2](https://www.youtube.com/watch?v=sTIbCQ9iU_U), [EP3](https://www.youtube.com/watch?v=H1x5DrrKct8), [EP4](https://www.youtube.com/watch?v=Z9Jh4mVoGjs)); Archers almost alone on ML1–ML3 at v2.0.3 ([C1](https://www.youtube.com/watch?v=63IPJ11KpKI)); Archer-dominated ML4, ML5 and ES5 in July 2026 ([ML4](https://steamcommunity.com/sharedfiles/filedetails/?id=3766743020), [ML5](https://steamcommunity.com/sharedfiles/filedetails/?id=3767276845), [ES5](https://steamcommunity.com/sharedfiles/filedetails/?id=3767277354)).
- Flyers as the one hard constraint: Warglaive "can't hit air targets" — [forum, Palandus](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/); "не стреляет по воздушным" — [guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3639825100); "i cant seem to kill even one goblin blimp and wave 5 has two… most other towers cant even hit air" (ES5) — [forum, bramsten](https://steamcommunity.com/app/2482250/discussions/0/832746626412077078/); "two air balloon things" at "section 2-level 5" (rec 208984929) — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all). In the Warglaive-heavy ES5 run Warglaive did only 4480 damage in the visible rows, and Frost / Archer / Fire carried it — [EP3 55:38](https://www.youtube.com/watch?v=H1x5DrrKct8&t=3338s).
- Tanky bosses as damage checks: Mad Mushroom on MT1 ("I've given up on this game because of that damn mushroom") — [forum](https://steamcommunity.com/app/2482250/discussions/0/684111558794827382/); ES4 boss on the bottom path "one-shots me with all the base health upgrades" — [forum](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/).
- Multi-lane pressure: ES4 quote in section 2; "You suddenly have to cover two paths and you can't afford to cover both effectively" (rec 233579017) — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all).
- Resistances are the developer's intended lever: "you can check individual resistances of different enemies in the Bestiary to use correct tower types for the enemy you are struggling with" — [forum, developer Shaimus, 19 May 2026](https://steamcommunity.com/app/2482250/discussions/0/832746626412077078/). The four stat blocks read show near-uniform resistances per enemy (e.g. Zeppelin Frost 50, others 30, Fire 0) — [EP4 41:08](https://www.youtube.com/watch?v=Z9Jh4mVoGjs&t=2468s).
- Low enemy variety: "only like 4-5 basic enemy types… they just scale hp… You dont really see maps with different wave varieties either" (rec 208123353); "There's a fast one, a fast one that flies, a normal one, a slow tanky one and a boss" (rec 209675234) — [reviews feed](https://store.steampowered.com/ajaxappreviews/2482250?json=1&filter=recent&language=all).
- The usual answer to a wall is grinding, not re-planning: "farm other levels and get runes until you can pass the level" — [forum, DirdamLaer](https://steamcommunity.com/app/2482250/discussions/0/769678769228427008/); "replaying previous levels for more upgrades feels more viable than experimenting with strategy" — [forum, Vulki Shayde, 9 Oct 2026](https://steamcommunity.com/app/2482250/discussions/0/769678769228287790/?ctp=4); runes "are made for the endgame to defeat the hardest levels" — [forum, developer, 10 Nov 2026](https://steamcommunity.com/app/2482250/discussions/0/769678769228287790/?ctp=4).

### Inferences
- Variety fails for three structural reasons visible in the level data: (1) every level uses the same roster in similar proportions, so a build that works once works again; (2) difficulty is a global health multiplier, which rewards the tower with the most meta-investment regardless of type; (3) build spots are abundant and every lane eventually shares a stretch, so one kill zone covers everything.
- The levels that did create distinct decisions are the ones that broke one of these: ES4 (no shared stretch, all lanes active at once), ES5 (flying bosses that a ground-only tower cannot touch), MT1 (a boss early, before gold for upgrades exists).
- For a design that wants no favourites, the reference suggests level-level levers that Goblin Buster uses only weakly: per-level enemy mixes with strong, non-uniform resistances; lanes dedicated to one enemy class; flyer routes that bypass the main kill zone; entrances that are all active from wave 1; scarce spots at convergence points.

### Gaps
- Complete ground / air targeting matrix of the 12 towers: not found (only Warglaive = ground-only is consistently reported).
- Resistances of Thief, Bomber, Bat rider, Berserker, Ogre Boss, Ogre Lord, the Dragon and all Hellfire enemies: not read.
- Player opinion on Hellfire Depths balance and on the three v2.0 towers: no forum post, review detail or video found.
- Speed and attack behaviour of each enemy type (whether any enemy attacks towers): not found.
