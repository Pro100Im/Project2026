# Outhold — game systems, in-run economy, meta-progression and balance history

Scope: Steam app 3767740, developer Tellus Games, released 12 Dec 2025. State of the game as of December 2026 = **v1.1.8 (13 Apr 2026)**, the last Steam news post found. Level layouts are out of scope here (another researcher covers them).

Every finding carries one evidence tag:

- **[DEV]** — stated by the developer (Steam news and patch notes, store page, developer forum reply) or shown in an image the developer published.
- **[SCREEN]** — visible in a screenshot (store page or a player's). Local copies are in `images/outhold/` and their names start with `sys_`.
- **[DATA 1.0.6]** — read from the game's own scripts and data inside the publicly served browser demo build labelled v1.0.6 (the Steam v1.0.6 patch is dated 14 Jan 2026). This is unofficial evidence. The developer has not published these numbers. The build is the demo build, although it contains the definitions of all 10 levels, Prestige Mode and the whole upgrade tree. It predates the March–April 2026 patches (v1.1.3–v1.1.8), so it describes the **pre-v1.1.3 game**; where a later patch changed a value, the finding says so. Values that could be compared with patch notes or screenshots matched, except for the conflicts flagged in the text.
- **[PLAYER]** — a player's claim in a forum thread, guide or comment. Not verified.

Units in [DATA 1.0.6] rows: distances are game units and one map cell is 128 units; speeds are units per second. "Triangle, square, star, hourglass, crown" are the five meta-currencies (section 6). "Coins" are the in-run currency. "Outhold" is the base the enemies walk to.

## 1. Towers: the full list, what each does, in-run levels, coin costs, refund value and auto-level rules

### Takeaway

Outhold has five buildable towers — Arrow (single-target direct damage), Pulse (area slow, no damage), Bank (coins, no attack), Lightning (chain damage) and Fire (area burn, no direct damage) — plus a Coin Cannon the player fires by hand, so only two towers deal direct damage and the rest multiply them. Each extra copy of a tower costs sharply more (Arrow: 1, 15, 50, 150, 300 coins), each in-run level costs a fixed ladder (Arrow: 10, 40, 100, 250) for about +25% per level with a square-root soft cap after level 4, and a tower that has not fought yet refunds 100% while a used one refunds 50%.

### Cited Findings

- **[DEV]** Fire Tower and Lightning Tower were added in demo v0.2.0 (30 Sep 2025) together with "rebalancing across the board" — [Steam news v0.2.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1811772772409138)
- **[DEV]** Bank Tower was added and the Slow Tower was renamed Pulse Tower in demo v0.1.0 (3 Sep 2025) — [Steam news v0.1.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1809869179995992)
- **[DATA 1.0.6]** Unlocks: the Arrow Tower node costs 1 triangle and a new save starts with exactly 1 triangle; Pulse Tower, Lightning Tower, Fire Tower, Bank Tower and Coin Cannon cost 1 star each. Every node of the tree descends from the Arrow Tower node — [web demo pack v1.0.6: gameplay/upgrade_tree/upgrades.gd, entities/token/tokens.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Coin costs (table below). The build price depends on how many towers of that type are standing now. Beyond the listed ladder the price is `last value × 1.5^(extra copies)`, rounded up to a multiple of 10 — [web demo pack v1.0.6: entities/tower/towers.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

| Tower | Build cost of the 1st, 2nd, 3rd… copy (coins) | Beyond the ladder | Level-up cost 1→2, 2→3, … | Max level | Coins to max one tower's levels |
|---|---|---|---|---|---|
| Arrow | 1 / 15 / 50 / 150 / 300 | 450, 680, 1020… | 10 / 40 / 100 / 250 | 5 | 400 |
| Pulse | 5 / 25 / 75 / 150 / 250 | 380, 570… | 25 / 75 / 250 | 4 | 350 |
| Bank | 20 / 100 / 250 / 1000 / 2000 / 4000 | 6000, 9000… | 20 / 150 | 3 | 170 |
| Lightning | 10 / 50 / 100 / 200 | 300, 450, 680… | 20 / 80 / 200 / 300 | 5 | 600 |
| Fire | 5 / 25 / 50 / 150 | 230, 340, 510… | 20 / 80 / 200 / 300 | 5 | 600 |

- **[DEV]** Just before release (v1.0.0, 10 Dec 2025) the developer "increased cost of leveling up the Bank Tower to level 3" and "of building additional Bank Towers after the first one" — [Steam news v1.0.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592120275)
- **[DATA 1.0.6]** Base stats (table below). Damage rolls ±20% (Lightning ±50%). No tower may exceed 5 shots per second. Towers shoot only while a wave is in progress. Targets are chosen by progress along the path (the enemy furthest ahead first) and a Marked enemy has top priority — [web demo pack v1.0.6: entities/tower/tower/tower.gd and the five tower scripts](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

| Tower | What a shot does | Base damage | Base rate | Base range | Gain per in-run level |
|---|---|---|---|---|---|
| Arrow | One projectile at one enemy. Direct damage, can crit | 15 | 1.0 shots/s | 300 (≈2.3 cells) | damage ×1.25, range ×1.1 |
| Pulse | Pulse around the tower: Slow on every enemy in range, no damage | Slow 50% for 0.5 s | 0.5 pulses/s | 250 (≈2.0 cells) | slow ×1.025, duration ×1.1, rate ×1.05, range ×1.15 |
| Bank | No attack. An enemy crossing the one adjacent path cell may drop coins | 25% drop chance | — | 1 adjacent cell | drop chance +25 points; +1 coin per drop at level 3 |
| Lightning | Strike on one enemy, then jumps to the nearest enemy not yet hit; each jump deals ×0.7 | 20 | 0.75 shots/s | 200 (≈1.6 cells); jump range 100 | damage ×1.25, rate ×1.1, range ×1.1, +1 jump |
| Fire | Applies Burn to every enemy within 100 units of its target. No direct damage | Burn 5 per tick | 1.0 shots/s | 200 (≈1.6 cells) | burn ×1.25, rate ×1.1, range unchanged |

- **[DATA 1.0.6]** Level scaling formula: `stat = base × multiplier^(L_eff − 1)`. `L_eff` equals the level up to level 4; above it `L_eff = 4 + sqrt(level − 4)`, so levels above 4 give diminishing returns (level 5 counts as 5, level 8 as 6, level 13 as 7, level 20 as 8) — [web demo pack v1.0.6: entities/tower/tower/tower.gd (level_multiply)](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Levels above the cap exist only with the crown upgrade "Uncapped Upside" ("Remove the max level cap on the Arrow Tower, Lightning Tower and Fire Tower"). In v1.0.6 every level above the ladder costs the last ladder value (250 or 300 coins) — [web demo pack v1.0.6: entities/tower/towers.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** v1.1.4 (10 Mar 2026): "Tower upgrade costs now keeps scaling up at level 5 and above." The new formula was not published — [Steam news v1.1.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1826362059932801)
- **[DATA 1.0.6]** "Earned Mastery" (3 levels, squares): each enemy a tower defeats cuts that tower's next level-up price by 0.5% per upgrade level, up to free; the counter resets on level-up — [web demo pack v1.0.6: entities/tower/towers.gd, gameplay/upgrade_tree/upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** v1.1.4 halved Earned Mastery to "0.25% per level (down from 0.5%)" — [Steam news v1.1.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1826362059932801)
- **[DATA 1.0.6]** Refund on demolish = (build price of the most recently built tower of that type + this tower's own level-up spend) × 100% if the tower has not taken part in a wave, otherwise × 50%. Upgrades raise the 50%: "Buyback Program" +5% × 5 levels and "Refurbished Riches" +25%, so 100% is reachable. Demolishing is allowed only between waves unless "Tactical Demolition" is bought — [web demo pack v1.0.6: entities/tower/tower/tower.gd (get_refund_amount), in-game text of Demolish Towers](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** "Bombastic Bankruptcy" (5 levels): a tower can be exploded instead of refunded, dealing 200% of its refund value per upgrade level as damage to nearby enemies — [web demo pack v1.0.6: gameplay/upgrade_tree/upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Arrow Tower growth through the tree: base damage 15 + 5 × (Reinforced Arrows 10 levels + Hardened Arrows 5 + Steel-Forged Arrows 3) = up to 105; fire rate +10% × (Arrow Barrage 2 + Rain of Arrows 1 + Light Arrows 3, the last at −5% damage each); range +10% × Eagle's Eye 5; crit chance 10% × Honed Arrows 3 + 5% × Deadeye 5 = 55%. Heavy Arrows (star): damage +700%, fire rate −80%. Multishot (star): a second arrow at 10% of base damage (+10% × 3). Premium Arrows: build price ×1.5, base damage +15%. Costly Training: level-up price ×1.5, per-level multiplier 1.30 instead of 1.25. Dancing Arrows: fire rate ×1.2 per tower level, per-level damage multiplier 1.15 instead of 1.25 — [web demo pack v1.0.6: entities/tower/arrow_tower/arrow_tower.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** v0.2.0: "Arrow Towers will now avoid targetting enemies that are already about to be defeated" — [Steam news v0.2.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1811772772409138)
- **[DATA 1.0.6]** The hourglass upgrade "Quickened Aim" (+10% Arrow fire rate × 2 levels) is defined in the upgrade table but no other script reads it in this build, so it appears to do nothing — [web demo pack v1.0.6: search for ARROW_TOWER_FIRE_RATE_3 across all scripts](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** The same kind of defect was fixed once before: in v0.2.2 "the Rain of Arrows upgrade … didn't actually do anything" — [Steam news v0.2.2](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1813041031330639)
- **[DATA 1.0.6]** Pulse Tower growth: slow +2% × Effectful Slow 5; duration +0.05 s × Lasting Slow 4 and +0.15 s × Shackles of Time 2; pulse rate +0.05 per second × Pulse Rate 3. "Charge Buff" (star): each pulse also charges towers in range by 0.25 s; Pulse Towers cannot be charged — [web demo pack v1.0.6: entities/tower/slow_tower/slow_tower.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** "The slowing effects don't stack, but having multiple pulse towers allow you to get higher uptime" — [Steam forum, developer reply](https://steamcommunity.com/app/3767740/discussions/0/695374081774699495/)
- **[DATA 1.0.6]** Bank Tower: drop chance = 25% + 10% × Risk Adjustment (5 levels) + 25% × (tower level − 1), capped at 100%, and always 100% for bosses and Vulnerable enemies. Coins per drop: 1 for a normal enemy, 4 for an elite, 10 for a boss (5 for a secondary boss part), plus Cash Cow (up to +2), plus 1 at tower level 3, plus 1 for an Accelerated enemy with Speeding Ticket. Options: "Token Tariff" +1 token per passing enemy (+1 more with Tariff Hike); "Death and Taxes" (star) damages each passing enemy by 1.5% of max health (+0.5% × 2) or a minimum of 25 scaled by tower level, with the Centipede Boss taking a tenth; "Cheap Shot" 50% / 100% chance to make it Vulnerable for 1 s (+1 s × 3); "Liquid Assets" turns the cell into a Pool — [web demo pack v1.0.6: entities/tower/bank_tower/bank_tower.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Lightning Tower growth: damage 20 + 5 × (High-Voltage 8 + AC/DC 8) = up to 100; fire rate +0.1 per second × (Lightning Storm 5 + Tempest Rush 3); jumps = tower level + Arc Extension 3 + Forked Lightning 3; damage kept per jump 0.7 + 0.1 × Sustained Current 3 (no loss at max); jump range +20% × Extended Arcs 3; crit 5% × Deadly Sparks 6; "Overkill" sends 20% × 3 (+20% × 2) of overkill damage to a nearby enemy; "Chain Surge" gives a 5% × 3 (+10% × 2) chance against Accelerated enemies not to spend a jump, at most 10 times per strike — [web demo pack v1.0.6: entities/tower/lightning_tower/lightning_tower.gd, lightning_strike.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Fire Tower growth: burn 5 + 2 × Scorch Force 5 = 15 per tick before the global burn multipliers in section 3; "Concentrated Fire" +30% × 5 when the shot hits only one enemy — [web demo pack v1.0.6: entities/tower/fire_tower/fire_tower.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Coin Cannon (star): hold the right mouse button; each shot spends 1 coin and deals 25 damage ±20%, 3 shots per second. Hard Currency +5 damage × 10, Solid Assets +5 × 5, Coin Blaster and Coin Artillery +50% damage per level for +1 coin per shot each, Cashback 25% chance to get the coin back, Lucky Shot crit 10% × 3, Auto Shoot fires at the Marked enemy — [web demo pack v1.0.6: entities/gem_stash/gem_stash.gd and gun_modes/](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** v1.1.3: "Auto Shoot" now targets "the frontmost enemy if nothing is Marked" — [Steam news v1.1.3](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1826362059929818)
- **[DATA 1.0.6]** Charge: "Charge immediately advances a tower's cooldown by the given amount of time." Sources: Pulse Tower Charge Buff 0.25 s per pulse, Early Charge 0.5 s × 5 on an early wave, Rallying Cry 0.1 s × 5 when the Outhold is hit, Nuclear Fission 0.15 s × 4 per explosion that touches the tower, Energy Loop 0.05 s × 3 on a Lightning crit. "Amped Up" adds +5% × 5 damage to the next shot of a charged tower and "Supercharged" lets that bonus stack 15 times — [web demo pack v1.0.6: in-game text and gameplay/upgrade_tree/upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Auto Level (milestone at 1,250 lifetime triangles): whenever the coin total changes and the toggle is on, the game buys the cheapest available tower level-up; the tooltip says "starting with the least expensive first" — [web demo pack v1.0.6: gameplay/level/level.gd (auto_upgrade_towers)](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** The on/off button for Auto Level during a run was added in v0.0.6 (4 Jun 2025) — [Steam news v0.0.6](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1801617199358621)
- **[SCREEN]** The tower menu shows "Upgrade" and "Refund" actions, and the Multicrit tooltip reads "Each level of triggered multicrit adds 100% more damage" (`sys_store_ss4.jpg`) — [Steam store page](https://store.steampowered.com/app/3767740/Outhold/)
- **[PLAYER]** "the arrow tower is technically the only one tower, whose purpose is dealing single target dps (fire and lightning are both multi target)" — [Steam forum, Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/695374081774610942/)

### Inferences

- Going wide beats going tall at the start. A second Arrow Tower costs 15 coins for +100% damage, while level 2 costs 10 coins for +25% damage and +10% range. The balance flips once the fourth and fifth copies cost 150–300 coins, so the number of build slots on a level, not coins alone, decides how wide a build can go.
- The square-root rule turns extra levels into a weak sink. With "Uncapped Upside", level 13 gives the power of "level 7" (about ×3.8 damage against ×2.4 at level 5). In v1.0.6 those levels were nearly free in long runs (flat 250–300 coins minus the Earned Mastery discount), which is exactly what broke Endless on its first day (section 8).
- A base Pulse Tower slows for 0.5 s every 2 s, i.e. 25% uptime. This is why slows that do not stack still reward several Pulse Towers and why the duration and rate upgrades matter more than the slow percentage.
- Only two of five towers deal direct damage, and two key multipliers key off direct hits (Poison bonus damage, Damage Link). A design that wants "no favourites" should note the consequence seen in section 9: the single-target direct-damage tower with the largest upgrade pool became the default carry.
- The refund rule makes repositioning free before a wave and half-price after it, and the price of a copy follows the number standing now, so selling and rebuilding does not inflate prices.

### Gaps

- The formula for level-up costs above level 5 introduced in v1.1.4: not found.
- Whether "Quickened Aim" was repaired after v1.0.6: not found.
- No developer-published stat table exists; all base numbers above come from the v1.0.6 data.
- The exact pre-v1.0.0 Bank Tower prices: not found.

## 2. Artifacts and enchants: the full list, the effect on each tower, how they are unlocked and limited

### Takeaway

There are five artifacts — Fire, Light, Ice, Earth, Wind — and each gives a different effect on each of the five towers (25 combinations; on a Bank Tower it changes the Coin Cannon instead). An artifact can enchant one tower per run, the artifact system opens at 4 stars, each further artifact needs a higher lifetime total of squares (50, 500, 2,500, 6,500, 12,500), and since v1.1.3 five Artifact Levels grant a second copy of each.

### Cited Findings

- **[DEV]** The five artifacts are "Light, Fire, Wind, Ice, and Earth" — [Steam news, 2 Mar 2026](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1825727806717592)
- **[DATA 1.0.6]** Unlock rule: the "Artifacts" milestone opens when the player has collected 4 stars in total. Each artifact is then a free milestone gated by lifetime squares collected: 50 for the first one chosen, 500 for the second, 2,500, 6,500 and 12,500 for the fifth, in whatever order the player picks. In-game text: "Every time you choose an Artifact, the next Artifact will have a higher Token cost." The node is flagged as not available in the demo — [web demo pack v1.0.6: entities/artifact/artifacts.gd, gameplay/upgrade_tree/upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Use rule: during a level an unlocked artifact is applied from the menu of a tower that has no enchant, at no coin cost; each artifact can be on one tower at a time and returns to the player if that tower is demolished — [web demo pack v1.0.6: entities/artifact/artifacts.gd, entities/tower/tower/tower.gd, tower_options.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[PLAYER]** "Click the tower (in mission) after unlocking the artifacts. There will be an enchant option." — [Steam forum, Jan 2026](https://steamcommunity.com/app/3767740/discussions/0/693123995207388803/)
- **[DEV]** Levels also contain pre-enchanted build slots. v1.0.4 "added more build slots and pre-enchanted slots to level 4-10 … to help give a bigger power boost"; the example image shows Level 5 with "two extra light enchanted slots" (`sys_patch104_level5_preenchanted_slots.png`) — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **[DATA 1.0.6]** Effect matrix (table below). Names are the in-game enchant titles; numbers are from the enchant scripts — [web demo pack v1.0.6: gameplay/enchant/*_enchant.gd and the English localisation](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

| Artifact | Arrow Tower | Pulse Tower | Lightning Tower | Fire Tower | Bank Tower → Coin Cannon |
|---|---|---|---|---|---|
| Wind | **Swiftshot**: fire rate +50%; +25% damage to Accelerated enemies | **Reverb**: charges itself by 0.5 s when one pulse slows 5 or more enemies | **Overdrive**: +3% fire rate per kill, up to +75% | **Flameflow**: fire rate +25%; Burn ticks twice as fast | **Gatling Gun**: fire rate ramps up while firing (starts at ×0.75) |
| Ice | **Cripple**: hits Slow by 15% for 1 s; +25% damage to Slowed enemies | **Echopulse**: 10% chance to Rewind slowed enemies about 1 s back along the path | **Frostshock**: 10% chance to Stun for 0.35 s | **Frostfire**: its Burn also Slows by 15% | **Cold Hard Cash**: hits Slow by 10%, +5% per hit, up to 65% |
| Fire | **Firebolt**: Burn = 15% of the hit per tick; 15% chance to Combust a burning target for up to 5 ticks | **Frostfire**: each pulse applies Burn of 15 per tick and Slow 15% | **Sparkfire**: Burn = 15% of the hit per tick | **Pyroclasm**: Burn damage +40% | **Coinflagration**: Burn = 15% of the hit per tick |
| Earth | **Enrage**: 25% chance on a kill to deal double damage at double fire rate for 3 s | **Binding Thorns**: Slow ×1.2 and 5 Poison stacks per pulse | **Ungrounded**: damage ×1.25 after each jump instead of falling | **Toxic Gas**: also applies Poison equal to 15% of the Burn damage | **Charge Gun**: hold to charge an Explosive coin |
| Light | **Marksman**: range +50% | **Farsweep**: range +50%; Slow lasts +0.25 s | **Storm's Reach**: +3 jumps; jump range +25% | **Fireball**: range ×3, fire rate −75%; a fireball flies in a cardinal direction, burns every enemy it passes and explodes at the end | **Rail Gun**: beam of 1,000 base damage with a 5 s cooldown |

- **[DEV]** v1.0.5 (19 Dec 2025): "Reduced the default frostfire slow effect on ice enchanted fire towers to 15% (down from 40%)" — [Steam news v1.0.5](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365096769)
- **[DATA 1.0.6]** The Bank Tower passes its enchant to the Coin Cannon; in-game text: "The Bank Tower transfers all of its Enchants to the Coin Cannon." — [web demo pack v1.0.6: entities/tower/bank_tower/bank_tower.gd, entities/gem_stash/gun_modes/](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[PLAYER]** With five enchanted Bank Towers "the cannon just took the enchantment of the last bank I placed" — [Steam forum, Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/695374430750211854/)
- **[DATA 1.0.6]** The Token Limit goal also caps the number of unlocked artifacts (0 on levels 1–4, then 1, 2, 2, 3, 4 on levels 5–9) — [web demo pack v1.0.6: gameplay/level/levels.gd, gameplay/challenges/token_limit_challenge.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** v1.1.3 (9 Mar 2026) added 5 Artifact Levels, "available after having reached the endgame". Each "will award you with one additional copy" of an artifact, so completing all gives "two of each artifact" (`sys_patch113_artifact_levels.gif`) — [Steam news, 2 Mar 2026](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1825727806717592)
- **[DEV]** v1.1.5 "fixed a bug that counted two of the same artifact as only one in the token limited modes" — [Steam news v1.1.5](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1826992588595488)
- **[DEV]** v1.1.8 fixed a bug "where you could enter an Artifact Level before meeting the Star Token requirement", so each Artifact Level has a star requirement — [Steam news v1.1.8](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1829528821314809)
- **[PLAYER]** A player quotes the in-game label of the second Artifact Level as "Available at 10 total (yellow stars) collected" — [Steam forum, 2026](https://steamcommunity.com/app/3767740/discussions/0/804596245555575177/)
- **[SCREEN]** A full-tree screenshot shows the five artifact gems at the top of the tree next to "Build Sets 1–5" (`sys_tree_prestige_onebuild_castorr.png`) — [Steam guide "Prestige - All levels, one build", 3 Jan 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3638228972)
- **[PLAYER]** "the Earth affinity Lightning tower will near solo carry two lanes. The Wind Lightning Tower will do the same once it's gotten enough kills" (Level 10, 16 Dec 2025) — [Steam forum](https://steamcommunity.com/app/3767740/discussions/0/792200849038412238/)
- **[PLAYER]** For the Level 5 goal of 15 lightning jumps players point to the Light artifact on a Lightning Tower plus the jump upgrades — [Steam forum, Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/695374430750250923/)
- **[PLAYER]** The Ice Pulse Tower's Rewind made bosses leave their path ("heads straight for my base") at launch — [Steam forum, 13 Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/792200576013359398/)
- **[DEV]** v1.0.2 fixed the Leaper Boss on level 7 heading "straight to the Outhold if hit by rewind at a specific time" — [Steam news v1.0.2](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592133879)
- **[DEV]** v1.0.6 fixed "an issue where rewound enemies would sometimes get stuck" — [Steam news v1.0.6](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1821922921810758)

### Inferences

- An "element" in Outhold is a behaviour modifier, not a damage type. No enemy resists or is weak to an element; the only immunity in the game is the Shielder's aura (section 4). A game that adds resistances per damage type is adding a layer Outhold does not have.
- The limit "one copy of each artifact per run" turns five artifacts into five assignment decisions per level, and the pre-enchanted slots make the level designer a co-author of the build: a Light slot in the right place invites a long-range tower there.
- The same element reads differently on each tower (Earth: burst on Arrow, poison on Pulse and Fire, growing chain on Lightning), which multiplies build variety without new towers — 5 towers and 5 artifacts give 25 variants.
- The artifact gate uses lifetime squares, the late-game currency, so artifacts arrive from Level 4 onward (the first squares drop on Level 4, section 4) and act as the mid-game power step.

### Gaps

- What the five Artifact Levels contain (waves, rules, star requirements per level other than "10" for the second): not found.
- Exact Rewind distance and the full Fireball numbers were read once from the scripts and not cross-checked against a tooltip screenshot.
- Whether any enchant number changed after v1.0.6: no patch note says so; not otherwise verifiable.

## 3. Status effects: exact rules, stacking, sources and synergies

### Takeaway

Outhold uses a small set of statuses with deliberately different stacking rules: Slow takes only the strongest source, Burn keeps the largest burn and adds 10% of the smaller one plus a tick, Poison is a pure additive stack that adds flat bonus damage to each direct hit, and Shock counts hits toward a stun. Cross-links between them (Multi-Combust, Arc Flash, Toxic Gas, Conducted Affliction, Painful Malaise) are where build depth comes from, and soft caps (burn above 1,000 per tick, poison above 100 stacks) keep the stacking from running away.

### Cited Findings

- **[DATA 1.0.6]** Burn: 3 ticks by default (+1 × Lingering Flames 5, +2 × Lasting Embers 3), 1 tick per second (Searing Frenzy +15% × 3; on Accelerated enemies and Runners +25% × 4 and +50% × 2). Tick damage = burn value × (1 + 25% × Intensified Flame 6 + 10% × Blazing Wrath 5 + 20% × Focused Fire 3, the last at −15% tick rate each). At most 20 burn entries per enemy — [web demo pack v1.0.6: gameplay/status_effects/burning_status.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Burn stacking: a new burn on a burning enemy adds one tick and merges as `larger burn + ratio × smaller burn`, ratio 10% (+5% × Stacked Heat 3 = 25%). In-game text of the Fire Tower: "it extends the effect by one tick and adds 10% of its damage to it" — [web demo pack v1.0.6: gameplay/status_effects/burning_status.gd (update_stack)](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** Stacking became the default in v1.0.4 (18 Dec 2025); before it, without the "Burn Stacking" star upgrade, a second Fire Tower "would only end up basically replacing the previous burn effect". Goal: "placing more Fire Towers should always provide a benefit" — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **[DEV]** v1.0.5 (19 Dec 2025): "Burn stacking now starts at 10% (down from 15%)" and one more level of Stacked Heat — [Steam news v1.0.5](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365096769)
- **[DATA 1.0.6]** Burn soft cap: tick damage above 1,000 becomes `1000 + (x − 1000)^0.75`, and if the result is above 2,500 it becomes `2500 + (y − 2500)^0.55` — [web demo pack v1.0.6: gameplay/status_effects/burning_status.gd (get_multiplied_damage), upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** v1.0.4: "Applying Burn beyond 1000 tick damage now has a reduced effect", aimed at endgame builds "snowballing a little too quickly" — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **[DATA 1.0.6]** Combust: "instantly deals damage based on the triggered number of Burn ticks, without consuming them". Triggers and tick counts: Multi-Combust (an Arrow multicrit on a burning enemy) 3 ticks; Firebolt (Fire artifact on Arrow, 15% per hit) 5 ticks; Disintegration Station (the Outhold's fiery pulse) 15 ticks; Arc Flash (a Shock discharge on a burning enemy) 50 ticks — [web demo pack v1.0.6: in-game keyword text, burning_status.gd, upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** Before v1.0.4 Combust "consumed all burn ticks to instantly deal the damage and triggered an explosion", which "completely ruined builds that were aiming to stack up a big burn over time"; v1.0.4 made it "a pure damage addition" — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **Conflict.** The v1.0.4 changelog text says Multi-Combust triggers "up to 5 ticks" and Arc Flash "up to 100 ticks", while the tooltip image in the same post shows Multi-Combust "up to 3 ticks" (`sys_patch104_combust_tooltip.png`) and the v1.0.6 data has 3 and 50. No patch note records the change — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **[DATA 1.0.6]** Other burn rules: burn ticks can crit with Third-Degree Burn (star, 5%) + Fourth-Degree Burn (5% × 3); Stoked Fire: a crit on a burning enemy adds a tick; Burn Spreading (star): each tick has a 7.5% (+2.5% × 2) chance to jump to the nearest non-burning enemy within 50 units; Burning Coals: Pools apply a burn of 10 per tick (× 2 levels, +10 × 2 with Molten Lava) — [web demo pack v1.0.6: gameplay/status_effects/burning_status.gd, upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Poison: stacks add up and no expiry was found. It deals no damage over time. In-game text: "When a Poisoned enemy takes direct damage, it suffers bonus damage equal to its current number of Poison stacks." Stacks above 100 count as `100 + (stacks − 100)^0.8`. The bonus triggers on direct hits and on lightning jumps — [web demo pack v1.0.6: gameplay/status_effects/poison_status/poison_status.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Poison sources: Poison Arrows (star) 2 stacks per hit, +1 × Venom Coating 3; Serpent's Strike: an Arrow crit adds 3% × 3 of its damage as stacks; Tainted Waters: Pools add 5 × 3 stacks; Charged Venom: +10 stacks on a charged shot; Toxic Exploitation: +1 / +2 stacks on Vulnerable enemies; Earth artifact on Pulse (5 stacks per pulse) and on Fire (15% of the burn) — [web demo pack v1.0.6: entities/tower/arrow_tower/arrow_tower.gd, gameplay/enchant/earth_enchant.gd, upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[PLAYER]** "Poison stacks increase the damage the monsters take. No DoT-effects." — [Steam forum, Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/695373728984449870/)
- **[DATA 1.0.6]** Slow: only the strongest slow on an enemy applies. A slow of 95% or more counts as a Stun. Exposing Slow: 5% × 5 chance that a slowed enemy also becomes Vulnerable for the same time; Crippling Slow: slowed enemies take +2% × 5 damage; Pools slow by 35% (Pool of Decay: 5% × 3 chance on any enemy death to leave a Pool for 5 s) — [web demo pack v1.0.6: gameplay/status_effects/slow_status.gd, entities/pool/pool_manager.gd, upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Damage Link (star): when a slowed enemy takes direct damage there is a 30% chance to deal 15% (+5% × Chains of Pain 5 = 40%) of it to every other enemy slowed by the same source; beyond 10 targets each further target takes ×0.65. "Shared Suffering" (crown) links across all slow sources — [web demo pack v1.0.6: gameplay/upgrade_tree/upgrades.gd, slow_status.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Shock (upgrade "Shock Therapy"): the first enemy of each Lightning Strike gains 1 Shock; at 5 Shocks it Discharges and is Stunned for 0.75 s (+0.5 s × Lingering Shock 2, +0.5 s Echoing Shock). Later discharges on the same enemy need 10, 20, 35, 75 Shocks and then double each time. Aftershock: +10% × 3 (+25% × 2 with Devastation) damage to Stunned enemies — [web demo pack v1.0.6: gameplay/status_effects/shock_status.gd, upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Vulnerable: +25% damage taken (+5% × Exploited Vulnerability 6; +50% × Unharmed Vulnerability 2 on enemies at full health). Sources: Mark (the player clicks one enemy; Auto Mark picks the enemy closest to the Outhold), Exposing Slow, the Bank Tower's Cheap Shot — [web demo pack v1.0.6: gameplay/status_effects/vulnerable_status.gd, upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** Vulnerability was added in v0.1.0 (3 Sep 2025) — [Steam news v0.1.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1809869179995992)
- **[DATA 1.0.6]** Accelerated: +50% move speed on the enemies of a wave that was still alive when the next wave was called early (section 5). Hooks on it: Accelerated Tokens, Speeding Ticket, Chain Surge, Accelerated Burn, Wind Arrow — [web demo pack v1.0.6: gameplay/status_effects/fast_status.gd, entities/spawn_point/spawn_manager.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Crit: ×1.5 (+10% × Deadly Precision 5, +10% × Critical Mastery 5). Multicrit (star): a crit can crit again up to the Multicrit Limit (1, +1 Steady Hand at tower level 3 or more, +1 Overdraw at level 5 or more) and each extra level adds 100% damage — [web demo pack v1.0.6: gameplay/health/damage.gd, upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Cross-status links: Conducted Affliction (star): 10% chance per jumped target to copy the first target's statuses (poison and burn at 25%, slow at 50% strength); Painful Malaise: +1% × 3 (+1% × 2) damage per unique status on the enemy; Last Stand: +0.25% × 3 base damage per point of damage the Outhold has taken; Capital Pains: +0.05% × 3 base damage per unspent coin, up to +30% — [web demo pack v1.0.6: gameplay/upgrade_tree/upgrades.gd, entities/tower/lightning_tower/lightning_strike.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Explosions: Bomb Brigade (star): Grunts have a 25% chance by tooltip (the data holds a 20% base in a pseudo-random ramp; +5% × 3) to spawn Explosive and explode on death for 15% of the killing hit within 100 units (Detonation Power +20% × 7, Armageddon +20% × 5); Volatile Vanguard: Runners and Leapers 15% × 2; Elite Explosions / Boss Bombardment: 5% × 3 chance per direct hit for 50% / 100% of the hit; Chainblast (star): 5% (+3% × 5) chance for an explosion to launch a Fireball; Nuclear Fission: explosions charge towers — [web demo pack v1.0.6: entities/enemy/enemy.gd, effects/explosion/explosion.gd, upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[PLAYER]** Before v1.0.4: "Burn Stacking + Stacked Heat … every 3/4 burn attacks effectively double the burn", giving "5-6 digit burn damage per tick" — [Steam forum, 16 Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/792200849038398271/)
- **[DATA 1.0.6]** One achievement asks for a single enemy "afflicted with Vulnerable, Burn, Slow, Shock, and Poison simultaneously" — [web demo pack v1.0.6: achievement text in the English localisation](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

### Inferences

- Each status has its own anti-runaway rule and they are worth copying as a set: "strongest only" for control (Slow), "largest plus a fraction" for damage over time (Burn), "additive with an exponent above a threshold" for per-hit bonuses (Poison), and "rising thresholds per repeat" for hard control (Shock stuns at 5, 10, 20, 35, 75…). The last one is a clean answer to stun-locking bosses.
- Poison's bonus is flat per hit, so it favours many small hits (fast arrows, multishot, lightning jumps) and loses value against bigger health pools unless stacks keep growing; Burn scales with the hit or with the tower level. The two reward opposite tower set-ups, which is a ready-made reason not to have one best build.
- The developer's own history shows the risk of statuses that consume each other: the first Combust rule punished the burn-stacking build and players had to un-buy upgrades to get stronger (section 9). The fix was to make every cross-status trigger additive.
- "+X% per unique status on the enemy" (Painful Malaise) and the five-status achievement both pay the player for mixing sources. In a game with elemental spells and resistances the same lever could reward covering several elements instead of stacking one.

### Gaps

- Whether Poison stacks ever expire: no expiry was found in the script; not confirmed by a developer statement.
- The exact pseudo-random ramp of the Explosive spawn chance: not analysed.
- Any status number changed after v1.0.6: not found in patch notes.

## 4. Enemies: types and special traits, health scaling, waves per level, Outhold health and leak damage

### Takeaway

The roster is small: three base enemies (Grunt, fast Runner, wall-jumping Leaper) with elite and boss versions, one support elite (Shielder, a periodic immunity aura) and three special bosses (Twin, Slime, Centipede). Difficulty comes from a per-wave "Enemy Health ×" multiplier that climbs from ×0.8 on Level 1 to ×120 on Level 9 (×85 to ×1,080 in Prestige) while the Outhold starts with only 3 health and any boss that reaches it deals 99.

### Cited Findings

- **[DATA 1.0.6]** Enemy table (below). Health in a level = `int(base health × multiplier)`; bosses usually carry an explicit health value per level instead — [web demo pack v1.0.6: entities/enemy/enemies.gd and the enemy scripts](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

| Enemy | Base health | Speed (units/s) | Coins on kill | Tokens | Damage to the Outhold | Special trait |
|---|---|---|---|---|---|---|
| Grunt | 50 | 100 | 2 | 1 | 1 | — |
| Grunt Elite | 300 | 100 | 5 | 6 | 3 | — |
| Runner | 50 | 250 | 3 | 1 | 1 | 2.5× Grunt speed |
| Runner Elite | 150 | 250 | 6 | 8 | 3 | — |
| Leaper | 50 | 90 | 3 | 1 | 1 (script default) | Jumps over walls at jump points: 2 cells at triple speed; cannot be rewound while jumping |
| Leaper Elite | 250 | 90 | 6 | 8 | not found | Same jump |
| Shielder (elite) | 300 | 40, or the speed of the slowest enemy it escorts up to 150 | 5 | 10 | 2 | Aura: 3 s on, 3 s off. Enemies inside are Shielded |
| Grunt Boss | 1200 | 60 | 30 | 50 | 99 | — |
| Runner Boss | 2500 | 165 | 40 | 50 | 99 | — |
| Leaper Boss | 2500 | 115 | 50 | 50 | 99 | Jumps walls |
| Twin Boss | 1200 | 60 | 50 | 50 | 99 | Two bodies share one pool of twice the listed health; when one dies the other speeds up (factor 2.5 in the data) |
| Slime Boss | 1200 | 37.5, rising per split up to 250 | 50 | 50 | 99 | Shared pool; each body holds 25% of it and splits in two on death, up to 5 splits, smaller and faster each time |
| Centipede Boss | 1200 | 100 | 100 | 50 | 99 | 10 segments sharing one health pool |

- **[DATA 1.0.6]** Shielded: all damage to a shielded enemy is set to 0 — burn ticks, lightning, explosions and the Bank Tower included. Two exceptions, both in the Arrow branch: "Piercing Shot" lets Arrow Towers deal 10% / 20% of their damage, and "Corrosion" lets Poison bonus damage through in full — [web demo pack v1.0.6: gameplay/status_effects/shielded_status.gd, entities/enemy/shielder/shielder.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Bosses drop no coins on death. With "Boss Yield" they drop 10% of their coin value each time they lose 10% of their health (+20% × 3 with Greater Yield) — [web demo pack v1.0.6: entities/enemy/enemy.gd (check_drop_boss_coins, drop_coins)](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Normal mode, per level (table below; totals are sums over the wave lists) — [web demo pack v1.0.6: gameplay/level/levels.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

| Level | Waves | Enemies | Enemy Health × (first → last wave) | Total enemy health | Final boss (health) | New enemy types |
|---|---|---|---|---|---|---|
| 1 | 5 | 39 | 0.8 | 3.0k | Grunt Boss 1,500 | Grunt |
| 2 | 6 | 139 | 1.0 | 18.9k | Grunt Boss 7,500 | Grunt Elite |
| 3 | 7 | 175 | 2.5 | 53.2k | Runner Boss 8,000 | Runner, Runner Elite |
| 4 | 7 | 169 | 3 → 6 | 91.0k | Runner Boss 15,000 | — |
| 5 | 8 | 246 | 5 → 6.5 | 175.2k | Twin Boss 2 × 20,000 | Leaper, Leaper Elite |
| 6 | 8 | 188 | 6 | 218.7k | Twin Boss 2 × 30,000 | Shielder |
| 7 | 7 | 272 | 6 → 9 | 408.5k | Leaper Boss 125,000 | — |
| 8 | 8 | 465 | 10 → 12 | 594.2k | Slime Boss 150,000 | — |
| 9 | 8 | 492 | 35 → 120 | 10.80M | Centipede Boss 3,500,000 | — |
| 10 | 1 continuous "Survive" wave | 658 | 8, with groups at ×15–150 | 7.23M | 46 bosses inside the stream: 12 each of Grunt, Runner and Leaper Boss, 2 Twin, 4 Slime, 4 Centipede | — |

- **[SCREEN]** The Level 1 card shows "Multipliers: Tokens 1.00x, Enemy Health 0.80x" (`sys_store_ss5.jpg`), Level 1 shows "Wave 4/5" (`sys_store_ss2.jpg`) and Level 3 shows "Wave 6/7" (`sys_store_ss3.jpg`); all three match the data — [Steam store page](https://store.steampowered.com/app/3767740/Outhold/)
- **[DATA 1.0.6]** Wave shape on Level 1: 1 Grunt, 2 Grunts, 10 Grunts, 25 Grunts, then the boss. On Level 8: 24, 55, 40, 70, 40, 80 and 155 enemies, then the boss — [web demo pack v1.0.6: gameplay/level/levels.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Spawn rules: a wave is a list of groups with a spawn cooldown, a delay, an "overlaps with previous" flag and a spawn-point index; pauses longer than 1.5 s are skipped when the field is empty — [web demo pack v1.0.6: entities/spawn_point/spawn_manager.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Prestige Mode, per level (table below). Enemy counts stay close to Normal; only health and token multipliers change — [web demo pack v1.0.6: gameplay/level/levels.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

| Level | Prestige Enemy Health × | Total enemy health | Final boss health | Ratio to Normal total |
|---|---|---|---|---|
| 1 | 150 | 535k | 250,000 | ×178 |
| 2 | 85 → 170 | 2.05M | 400,000 | ×108 |
| 3 | 100 → 255 | 4.20M | 400,000 | ×79 |
| 4 | 150 → 400 | 5.74M | 750,000 | ×63 |
| 5 | 140 → 220 | 6.93M | 2 × 1,000,000 | ×40 |
| 6 | 150 → 300 | 8.80M | 2 × 1,250,000 | ×40 |
| 7 | 150 → 270 | 7.74M | 2,500,000 | ×19 |
| 8 | 200 → 480 | 8.45M | 2,500,000 | ×14 |
| 9 | 270 → 1,080 | 93.27M | 40,000,000 | ×8.6 |

- **[DATA 1.0.6]** Outhold health = 3 + Reinforced Defenses (1 × 5, triangles) + Fortified Defenses (10 × 3, hourglasses) + Unbreakable Defenses (3 × 4, squares), i.e. 3 at the start and 50 at most — [web demo pack v1.0.6: entities/core/core.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Leak: an enemy that reaches the Outhold deals its damage value and is removed. It gives no tokens or coins unless "Ashes to Riches" (tokens) and "Reclaimed Losses" (50% × 2 of its coins) are bought. In Prestige Mode every leak deals ×5, capped at 99 — [web demo pack v1.0.6: entities/core/core.gd, entities/enemy/enemy.gd (get_core_damage)](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Outhold reactions: "Burning Vengeance" (star) — a burn pulse when hit, at most once per 3 s; "Rallying Cry" — charges all towers when hit; "Emergency Repairs" (crown) — heal for coins (section 5); "Early Bird Gets the Burn" (crown) — the first enemy of each wave starts burning — [web demo pack v1.0.6: entities/core/core.gd, upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** v1.0.4: "The level 7 boss has had its HP and movement speed reduced" — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **[DEV]** v1.0.2: "The difficulty of level 5 and 6 have been reduced to better smooth out the progression curve" — [Steam news v1.0.2](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592133879)
- **[DEV]** v1.1.6 (27 Mar 2026): "The enemy pathing system has been rewritten. Enemies will now split more evenly across maps with multiple paths" — [Steam news v1.1.6](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1828441623104647)
- **[DEV]** Elite and boss versions of the Runner were added in v0.1.0 — [Steam news v0.1.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1809869179995992)
- **[PLAYER]** "the shield grunts … can get annoying but Arrow Tower got 2 way to deal damage to them as opposed to any other tower" — [Steam forum, Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/695374081774610942/)
- **[PLAYER]** In Prestige, leaking elites hit for 15 ("if you can tank their 15 dmg hits"), consistent with 3 × 5 — [Steam guide "prestige levels 6 to 9", Dec 2025](https://steamcommunity.com/sharedfiles/filedetails/?id=3624209724)

### Inferences

- Total enemy health per level grows ×6, ×2.8, ×1.7, ×1.9, ×1.25, ×1.9, ×1.45 and then ×18 from Level 8 to Level 9. The curve is gentle in the middle and has one deliberate wall at the end, which matches where players report having to farm.
- Health per coin earned from kills (total health ÷ kill coins from section 5) rises from about 40 on Level 1 to 426 on Level 8 and about 4,700 on Level 9. In-run coins buy the same things on every level, so almost all of that gap has to be closed by the meta tree. That is the incremental loop expressed in one number.
- Prestige does not simply multiply everything by one factor: it lifts Level 1 by ×178 and Level 9 by ×8.6, flattening levels 1–8 into a 0.5M–9M band. Kill coins stay the same, so Prestige Level 1 asks a finished meta build to win with the coin budget of a tutorial level (76 kill coins). It tests the tree, not the in-run economy.
- The Shielder is the only resistance-like mechanic and both answers to it sit in the Arrow branch. A "no favourites" design would spread the counters across branches; here the counter placement reinforces the favourite.
- An Outhold with 3 health and bosses that deal 99 makes two different fail states: chip damage from leaks (tunable, healable, even useful through Last Stand) and a hard "boss must die" check.

### Gaps

- Leaper Elite damage to the Outhold: not found in the script (scene files were not decoded).
- Endless Mode wave lists and health scaling formulas (added in v1.1.3, after the data build): not found.
- Whether level waves or multipliers changed after v1.0.6 apart from the Endless-only changes: no patch note says so.
- Pre-v1.0.2 values of Levels 5–6 and the pre-v1.0.4 Level 7 boss: not found.

## 5. In-run economy: starting coins, coins per kill, Bank Tower and interest, Early Wave bonus, healing, tile purchases, what is kept after a loss

### Takeaway

A run starts with 1 coin (up to 76 with upgrades), each kill pays 2–6 coins, and a whole level pays only 76 coins on Level 1 and about 2,300 on Level 9, so coins stay scarce by design. The levers on top are an Early Wave bonus of 25–50% of the unfinished wave's coin value, optional interest of 5–15% per wave, Bank Towers and a few coin-drop upgrades. A lost run still pays its tokens, including a share of the boss's tokens by damage dealt; coins never carry over.

### Cited Findings

- **[DATA 1.0.6]** Starting coins = 1 + Coin Bank (5 × 5 levels, triangles) + Coin Vault (10 × 5 levels, squares), i.e. from 1 to 76 — [web demo pack v1.0.6: entities/gem_stash/gem_stash.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Coins per kill: Grunt 2, Runner and Leaper 3, Grunt Elite and Shielder 5, Runner Elite and Leaper Elite 6; "Coin Drops" (star) adds +1 to every kill; "Golden Arrows" gives each Arrow hit a 5% × 5 chance to drop a coin — [web demo pack v1.0.6: entities/enemy/enemies.gd, upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Kill coins available per Normal level, without any upgrade: L1 76, L2 330, L3 561, L4 607, L5 818, L6 661, L7 1,063, L8 1,395, L9 2,276, L10 2,068 (sums over the wave lists; bosses pay nothing on death) — [web demo pack v1.0.6: gameplay/level/levels.gd, entities/enemy/enemies.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[SCREEN]** Store screenshots show 31 coins at Wave 4/5 of Level 1 and 71 coins at Wave 6/7 of Level 3 (`sys_store_ss2.jpg`, `sys_store_ss3.jpg`) — [Steam store page](https://store.steampowered.com/app/3767740/Outhold/)
- **[DATA 1.0.6]** Early Spawn (milestone at 250 lifetime triangles): the next wave may be started before the current one is cleared. The player instantly gains `ceil(sum of the base coin value of every remaining enemy of the current wave, alive or not yet spawned × (25% + 5% × Early Coins, 5 levels))`. The remaining enemies become Accelerated (+50% speed) and spawning runs at double speed. The last wave cannot be called early; instead it can be accelerated for 5 s at a time with no bonus — [web demo pack v1.0.6: entities/spawn_point/spawn_manager.gd (get_early_spawn_rewards), in-game text of Early Spawn](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[SCREEN]** The button reads "Early Wave 7 [Space]" with a "+29" coin preview on Level 3 (`sys_store_ss3.jpg`) — [Steam store page](https://store.steampowered.com/app/3767740/Outhold/)
- **[DEV]** v0.1.0 changed Early Spawn "to be more intuitive and also more rewarding when used tactically" — [Steam news v0.1.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1809869179995992)
- **[DEV]** In the first prototype Early Spawn was a paid upgrade: update 0.0.4 changed its cost "to 50 green tokens (was 1 star token)". In v1.0.6 it is a free milestone — [itch devlog 0.0.4](https://tellusgames.itch.io/outhold/devlog/955993/update-004)
- **[DATA 1.0.6]** Early-wave add-ons: Early Charge charges all towers by 0.5 s × 5 (+1.5 s First Strike); Accelerated Tokens +25% × 2 tokens from Accelerated enemies; Speeding Ticket +1 Bank coin from them — [web demo pack v1.0.6: gameplay/upgrade_tree/upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Interest, "The Rich Get Richer" (3 levels, squares): after each completed wave except the last, gain `floor(5% × upgrade level × unspent coins)`, so up to 15% per wave — [web demo pack v1.0.6: entities/gem_stash/gem_stash.gd (earn_interest), gameplay/level/level.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Bank Tower income: see section 1. With Risk Adjustment at 5 the chance is 75% at tower level 1 and 100% at level 2 — [web demo pack v1.0.6: entities/tower/bank_tower/bank_tower.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Healing, "Emergency Repairs" (crown): pay coins to heal the Outhold by 3 (+1 × 2 with Enhanced Repairs); the price is `15 × 2^(heals already bought)`: 15, 30, 60, 120… — [web demo pack v1.0.6: entities/core/core.gd (get_heal_cost)](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Coins are picked up from the field; "Auto Collect" (milestone at 5,000 lifetime triangles) collects them automatically — [web demo pack v1.0.6: in-game text of Auto Collect](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Coin sinks other than towers: Coin Cannon shots (1–5 coins each), healing, and saving for "Coin Converter" (10% × 5 of unspent coins become tokens on a win), "Capital Pains" (damage per unspent coin) or the Level 4 goal (finish with 500 coins) — [web demo pack v1.0.6: gameplay/level/level.gd, upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Tile purchases do not exist in the campaign in v1.0.6: towers go only on preset build slots — [web demo pack v1.0.6: entities/build_point/build_point.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** In Endless Mode (v1.1.3) "you will also be able to use coins to unlock additional build slots on any tile of the level" — [Steam news, 2 Mar 2026](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1825727806717592)
- **[DEV]** The developer's GIF of Endless Level 1 shows an "Unlock" pop-up priced 100 coins on an empty tile (`sys_patch113_endless_buy_slots.gif`) — [Steam news, 2 Mar 2026](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1825727806717592)
- **[DATA 1.0.6]** After a loss the player keeps tokens: for each enemy type, `round(sum of token drops of defeated enemies × (1 + 10% × Bonus Tokens, 5 levels) × the level's token multiplier)`; if the boss was alive, also `round(share of boss health removed × boss tokens)`; plus Bank "Token Tariff" tokens. Only a win adds: Coin Converter, the first-clear star, and the Time Trial, Build Specialization and Token Limit rewards. Coins and towers never carry over — [web demo pack v1.0.6: gameplay/level/level.gd (calculate_rewards)](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[PLAYER]** Reviewers' impression (paraphrased): there is "no punishment for losing" and about 70% of the game takes about 4 hours — [Pocket Gamer, App Army](https://www.pocketgamer.com/outhold/app-army-assemble)
- **[PLAYER]** "the only way to advance in this game is to lose" (a complaint, Feb 2026) — [Steam forum](https://steamcommunity.com/app/3767740/discussions/0/755050863145270568/)
- **[PLAYER]** "It's not a strategy game - you cannot complete stage I at first attempt" (demo, Sep 2025) — [Steam forum](https://steamcommunity.com/app/3767740/discussions/0/599662719723985236/)
- **[PLAYER]** A player reports needing "like 6-8 runs" on the first levels of the demo before an "income ramp" set in (June 2025) — [Steam forum](https://steamcommunity.com/app/3767740/discussions/0/599656378433379991/)
- **[PLAYER]** Token Limit Level 2 trick: 4/5 Coin Bank "lets me immediately rush wave 1 for 8 coins" — [Steam forum, Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/695374081774692609/)
- **[PLAYER]** Hard Prestige runs: sell out-of-reach towers near the end of a wave "for interest", and heal the Outhold 2–4 times — [Steam guide "prestige levels 6 to 9", Dec 2025](https://steamcommunity.com/sharedfiles/filedetails/?id=3624209724)
- **[PLAYER]** Endless, wave 33 and later: "the Early Wave bonus is at 1000+ gold on boss waves"; "three banks adds up FAST" — [Steam guide "Endless Guide", 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3727495873)
- **[SCREEN]** An Endless Level 9 result screen at 54 waves lists damage by source: Poison 45B (48%), Bank Tower 22B (24%), Combust 14B (16%), Burn 4B (5%), Explosion 2B, Lightning Tower 2B, Damage Link 850M, Overkill 796M, Arrow Tower 436M (`sys_endless_L9_stats_phoenix.png`) — [Steam guide "Endless Guide", 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3727495873)

### Inferences

- The early coin budget is tiny on purpose. On Level 1 the whole level pays 76 coins while the third Arrow Tower costs 50 and level 3 of a tower costs 40, so the first purchases in the meta tree (Coin Bank +5 coins per level for 3, 10, 20… triangles) are felt immediately. A few coins of starting money are worth more than any damage upgrade in the first minutes.
- The Early Wave bonus is the game's risk dial. Calling every wave the moment the previous one starts can add up to 25–50% of all non-boss kill coins up front (for example up to about +700 on Level 8) and makes enemies worth more tokens, at the price of +50% enemy speed and double spawn density. It also feeds the Time Trial. One mechanic serves greed, speed and farming at once.
- One Bank Tower at 100% drop chance pays 1 coin per normal enemy and 4 per elite that walks past it. On Level 8 that is roughly +740 coins if every enemy passes it, about half of the 1,395 kill coins, and more at tower level 3. Banks are therefore strongest on single-path maps and next to the spawn, and players do call them mandatory (section 9).
- Percent-of-max-health damage (the Bank Tower's "Death and Taxes") and per-hit bonuses (Poison) dominate the deep Endless damage chart because they scale with enemy health or hit count for free. Any percent-health effect needs a cap or a boss exception if the game has an endless mode.
- Keeping tokens on a loss, with partial credit for boss damage, removes the "wasted run" and is the reason the game can afford hard walls. The trade-off is the perception quoted above that losing is the intended way to progress.

### Gaps

- The price curve for buying tiles in Endless beyond the single "100" seen in the GIF: not found.
- Whether Endless changes kill coins or interest: not found.
- No developer-published table of coin values exists; all numbers above are from the v1.0.6 data.

## 6. Meta-progression: the five currencies, how each is earned, the upgrade tree, refunds, build sets and shortcuts

### Takeaway

The tree has 189 nodes in the v1.0.6 data: 174 purchasable nodes (466 levels) that cost 68,715 triangles, 53,600 squares, 19 stars, 36 hourglasses and 36 crowns in total, plus 15 free milestones unlocked by lifetime totals. Triangles and squares are farmed from kills, while stars, hourglasses and crowns are one-time rewards whose total supply (19, 36, 36) exactly equals what the tree costs. Every upgrade can be refunded for free at any time, so the tree works as a loadout that players rebuild per level, with five saved Build Sets.

### Cited Findings

- **[DEV]** Store description: "all upgrades can be refunded for free", "around 4-5 hours of gameplay across 10 levels, with some additional endgame content"; price $6.99; 15 achievements — [Steam store API, appdetails](https://store.steampowered.com/api/appdetails?appids=3767740&l=english)
- **[DATA 1.0.6]** Currencies and their caps: BASIC (teal triangle) and ADVANCED (blue square) cap at 100,000 each; STAR, TIME (pink hourglass) and CHALLENGE (green crown) cap at 50. A new save starts with 1 triangle. At most 10,000 triangles carry over from the demo — [web demo pack v1.0.6: entities/token/tokens.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** "There will however be a migration limit of 10,000 triangle tokens from the demo into the full game" — [Steam news v1.0.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592120275)
- **[DATA 1.0.6]** How each currency is earned (pre-v1.1.3): triangles and squares from defeated enemies (the level decides which enemies pay squares), from Coin Converter and from Bank "Token Tariff"; 1 star for the first Normal clear of each of 10 levels and 1 for the first Prestige clear of each of levels 1–9 (19 in total); 1 hourglass per first Time Trial (9) and 3 per Token Limit (27), 36 in total; 1 crown per first Build Specialization (9) and 3 per Token Limit (27), 36 in total — [web demo pack v1.0.6: gameplay/level/level.gd (calculate_rewards), gameplay/level/levels.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Token multipliers and base token income per clear (table below; income = tokens of all enemies × the level multiplier, before Bonus Tokens, Accelerated Tokens, Coin Converter and Token Tariff) — [web demo pack v1.0.6: gameplay/level/levels.gd, entities/enemy/enemies.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

| Level | Normal Tokens × (triangle / square) | Normal income (triangles / squares) | Prestige Tokens × (triangle / square) | Prestige income (triangles / squares) |
|---|---|---|---|---|
| 1 | 1.0 / — | 88 / 0 | 10 / 10 | 380 / 500 |
| 2 | 1.25 / — | 410 / 0 | 5 / 7.5 | 1,230 / 750 |
| 3 | 1.5 / — | 910 / 0 | 3.5 / 5 | 1,634 / 1,500 |
| 4 | 3.0 / 1.0 | 1,557 / 100 | 7.5 / 3.5 | 892 / 1,400 |
| 5 | 4.0 / 1.0 | 724 / 552 | 15 / 2.5 | 1,860 / 1,430 |
| 6 | 3.0 / 0.5 | 567 / 313 | 15 / 2.5 | 1,635 / 1,590 |
| 7 | — / 0.5 | 0 / 652 | 5 / 2.5 | 1,850 / 1,790 |
| 8 | — / 0.75 | 0 / 1,049 | — / 5 | 0 / 3,960 |
| 9 | — / 0.5 | 0 / 1,529 | — / 2 | 0 / 5,924 |
| 10 | — / 0.35 | 0 / 1,530 | no Prestige | — |
| Sum | | 4,256 / 5,725 | | 9,481 / 18,844 |

- **[DATA 1.0.6]** Which enemies pay squares in Normal: only the boss on Level 4; elites and the boss on Level 5; elites, Shielders and the boss on Level 6; every enemy from Level 7 on — [web demo pack v1.0.6: gameplay/level/levels.gd (advanced_token_enemies)](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Tree size: 189 nodes = 174 purchasable + 15 milestones. Purchasable nodes by currency: triangles 50 nodes / 198 levels / 68,715; squares 62 nodes / 203 levels / 53,600; stars 19 nodes / 19; hourglasses 18 nodes / 30 levels / 36; crowns 25 nodes / 34 levels / 36 — [web demo pack v1.0.6: gameplay/upgrade_tree/upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Branch sizes (purchasable nodes; triangles + squares to max): Arrow 35 nodes (9,452 + 13,350); Lightning and status spreading 26 (11,700 + 10,325); Fire and burn 20 (5,575 + 5,850); Explosions 18 (11,515 + 8,875); Pulse, slow and charge 16 (8,275 + 3,700); Outhold 15 (2,110 + 2,950); Bank 11 (3,525 + 650); Coin Cannon 9; Mark and Vulnerable 4; economy, tokens, early waves and demolish 20 — [web demo pack v1.0.6: gameplay/upgrade_tree/upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** The 19 star nodes: Pulse Tower, Lightning Tower, Fire Tower, Bank Tower, Coin Cannon (the five unlocks), Multishot, Multicrit, Heavy Arrows, Poison Arrows, Bomb Brigade, Chainblast, Damage Link, Charge Buff, Burning Vengeance, Coin Drops, Third-Degree Burn, Burn Spreading, Conducted Affliction, Death and Taxes — [web demo pack v1.0.6: gameplay/upgrade_tree/upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Milestones are free and switch on when the lifetime total of a currency reaches a threshold, whether or not it was spent (table below) — [web demo pack v1.0.6: gameplay/upgrade_tree/upgrades.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

| Milestone | Threshold (lifetime total) | Gives |
|---|---|---|
| Tower Levels | 10 triangles | In-run tower level-ups |
| Demolish Towers | 100 triangles | Demolish with 100% / 50% refund |
| Early Spawn | 250 triangles | Early wave start and its coin bonus |
| Time Trial | 500 triangles | The Time Trial goal on each level |
| Auto Level | 1,250 triangles | Auto level-up toggle |
| Build Challenges | 2,500 triangles | The Build Specialization goal on each level |
| Build Sets | 2,500 triangles | Five saved builds |
| Auto Start Wave | 3,500 triangles | Auto start toggle |
| Auto Collect | 5,000 triangles | Coins are collected automatically |
| Artifacts | 4 stars | The artifact system |
| 1st to 5th artifact | 50 / 500 / 2,500 / 6,500 / 12,500 squares | One artifact each |

- **[DEV]** "Milestone Upgrades" that "stay enabled once a certain threshold of tokens has been reached" were introduced with the tree redesign in v0.1.0 — [Steam news v0.1.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1809869179995992)
- **[DATA 1.0.6]** Tree rules: each node has one parent and becomes purchasable as soon as the parent has at least one level; nodes further away stay hidden or appear undiscovered. A right-click removes one level and returns its full cost; removing a node's last level also resets everything below it. "Reset Build" refunds the whole tree — [web demo pack v1.0.6: gameplay/upgrade_tree/upgrades.gd (update_activation_level, reset)](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[SCREEN]** An early-game tree shows many "?" nodes and a counter "240 / 301" triangles (`sys_store_ss1.jpg`); another tree screen shows a "Refund All" button under the token counters "3117 / 3276", "2 / 2" stars and "1 / 1" hourglass (`sys_store_ss5.jpg`) — [Steam store page](https://store.steampowered.com/app/3767740/Outhold/)
- **[SCREEN]** A late-game tree shows "Spent / Total": triangles 41,840 / 80,849, squares 34,175 / 91,050, stars 10 / 19, hourglasses 22 / 36, crowns 15 / 32, a "Reset Build" button, "Build Sets 1–5" and a playtime of 05:50:38 (`sys_tree_prestige_onebuild_castorr.png`) — [Steam guide "Prestige - All levels, one build", 3 Jan 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3638228972)
- **[DEV]** The developer's save-slot image shows a save at 04:52:40 with 29,475 triangles, 21,475 squares, 9 stars, 8 hourglasses, 10 crowns and "72% Completed" (`sys_patch113_save_slots.png`); v1.1.3 added 3 save slots — [Steam news, 2 Mar 2026](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1825727806717592)
- **[DEV]** Build Sets ("switch between 5 different saved builds") arrived in v0.9.4 (28 Nov 2025) — [Steam news v0.9.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1817483467039353)
- **[DATA 1.0.6]** Build Sets tooltip: "Hold the Shift key while clicking to copy the current build into the selected set." — [web demo pack v1.0.6: English localisation](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** Shortcut: hold Shift in the tree "to quickly add and remove multiple levels" (v0.2.2) — [Steam news v0.2.2](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1813041031330639)
- **[DEV]** Shortcut: pan the tree "with WASD and arrow keys" (v1.0.2) — [Steam news v1.0.2](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592133879)
- **[DEV]** Clicking the token list switches between "spent / total and unspent / total" displays (v0.2.0) — [Steam news v0.2.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1811772772409138)
- **[PLAYER]** "Shift + Left Click will max the node and all nodes before it"; "Shift + Right Click will empty the node and all nodes after it" — [Steam guide "Token Limit - The easy way", Jan 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3637000969)
- **[DEV]** v1.0.4 raised the maximum level of Reinforced Arrows, Hardened Arrows, Exploited Vulnerability, High-Voltage, AC/DC, Deadly Sparks, Venom Coating and Detonation Power "so that you always have something to farm towards even when stuck" — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **[DEV]** Demo history of the cap: v0.1.1 (3 Sep 2025) "bumped the maximum number of collectable basic tokens to 20,000" — [Steam news v0.1.1](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1809869180000228)
- **[DEV]** v0.2.1 (7 Oct 2025) removed "the 20 000 token limit" — [Steam news v0.2.1](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1811772772634573)
- **[PLAYER]** "How the hell do you have 70k of each token at level 9. I just beat it with 40k and 20k of each." Reply: "you can freely just farm in the game" — [Steam forum, Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/792200576013307948/)
- **[DATA 1.0.6]** Full list of the 174 purchasable upgrades as of v1.0.6 (tables below). "Cost per level" is in the named currency; "Effect text" is the in-game description with the per-level value filled in. Known later changes: Earned Mastery 0.25% per level since v1.1.4 — [web demo pack v1.0.6: gameplay/upgrade_tree/upgrades.gd and the English localisation](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

**Arrow Tower (incl. crit, multishot, poison)** (35 nodes)

| Upgrade | Token | Max lvl | Cost per level | Total | Effect text (numbers = per level) |
|---|---|---|---|---|---|
| Arrow Tower | triangle | 1 | 1 | 1 | Unlocks the Arrow Tower. Towers can be built by clicking on any empty tower slot, if you have enough Coins. |
| Reinforced Arrows | triangle | 10 | 3 / 5 / 15 / 50 / 150 / 500 / 800 / 1250 / 1750 / 2500 | 7023 | Raise the Arrow Tower’s base damage by 5. |
| Premium Arrows | square | 1 | 250 | 250 | Raises the base damage of Arrow Towers by 15%, but increases their Coin cost to build. |
| Costly Training | square | 1 | 250 | 250 | Leveling up an Arrow Tower increases the base damage by an additional 5%, but the cost to level up is now higher. |
| Arrow Barrage | triangle | 2 | 3 / 50 | 53 | Raise the Arrow Tower’s base fire rate by 10%. |
| Rain of Arrows | hourglass | 1 | 1 | 1 | Raise the Arrow Tower’s base fire rate by an additional 10%. |
| Quickened Aim | hourglass | 2 | 1 / 2 | 3 | Raise the Arrow Tower’s base fire rate by an additional 10%. |
| Honed Arrows | triangle | 3 | 25 / 100 / 400 | 525 | Raise the Arrow Tower’s chance to deal a critical hit by 10%. |
| Deadly Precision | triangle | 5 | 50 / 100 / 150 / 250 / 400 | 950 | Raise all critical hit damage by 10%. |
| Multicrit | star | 1 | 1 | 1 | Raise the Multicrit Limit by 1. Each critical hit has a chance to re-trigger for even more damage, chaining up to the Multicrit Limit. Each level of triggered Multicrit adds 100% more damage. |
| Multi-Combust | square | 1 | 250 | 250 | Multicritting a Burning enemy causes it to Combust for up to 3 ticks. |
| Steady Hand | square | 1 | 50 | 50 | Raise the Multicrit Limit by an additional 1 for any Arrow Tower at level 3 or above. |
| Heavy Arrows | star | 1 | 1 | 1 | Raise the base damage of the Arrow Tower by 700%, but reduce its fire rate by 80%. |
| Eagle’s Eye | square | 5 | 50 / 100 / 250 / 500 / 750 | 1650 | Increase the range of the Arrow Tower by 10%. |
| Deadeye | square | 5 | 50 / 100 / 250 / 500 / 750 | 1650 | Raise the Arrow Tower’s chance to deal a critical hit by an additional 5%. |
| Critical Mastery | square | 5 | 50 / 100 / 250 / 500 / 750 | 1650 | Raise all critical hit damage by an additional 10%. |
| Overdraw | crown | 1 | 1 | 1 | Raise the Multicrit Limit by an additional 1 for any Arrow Tower at level 5 or above. |
| Longshot | square | 1 | 500 | 500 | The Arrow Tower deals 2.5% more damage for every 100 range units between the tower and its target. |
| Big Game Hunter | crown | 1 | 1 | 1 | The Arrow Tower has a 10% increased chance to deal a critical hit against unharmed enemies. |
| Hardened Arrows | square | 5 | 50 / 250 / 500 / 750 / 1000 | 2550 | Raise the Arrow Tower’s base damage by an additonal 5. |
| Steel-Forged Arrows | square | 3 | 100 / 200 / 400 | 700 | Raise the Arrow Tower’s base damage by an additonal 5. |
| Piercing Shot | square | 2 | 100 / 250 | 350 | The Arrow Tower is able to deal 10% of its damage against Shielded enemies. |
| Tactical Hold | crown | 1 | 1 | 1 | Stop an Arrow Tower from firing by hovering over it and pressing the D key or Middle Mouse Button. Press the key again to resume shooting. |
| Multishot | star | 1 | 1 | 1 | Arrow Towers fire an additional arrow on each shot at 10% of the tower's base damage. The second arrow will prioritize targeting a different enemy, if within range. |
| Lab Leak | crown | 1 | 2 | 2 | Leveling up a Arrow Tower to level 5 causes it to fire a third arrow on each shot, dealing 10% of the tower’s base damage. |
| Double Threat | triangle | 3 | 100 / 300 / 500 | 900 | The Arrow Tower's secondary arrows deal an additonal 10% of the tower's base damage. |
| Poison Arrows | star | 1 | 1 | 1 | The Arrow Tower now applies 2 stacks of Poison on any enemy that it hits. |
| Venom Coating | square | 3 | 100 / 250 / 500 | 850 | The Arrow Tower adds an additional 1 stack(s) of Poison on each hit. |
| Corrosion | square | 1 | 300 | 300 | Shielded enemies take full damage from Poison. |
| Tainted Waters | square | 3 | 100 / 200 / 400 | 700 | Pools now also apply 5 stacks of Poison to any enemy that enter them. |
| Serpent’s Strike | square | 3 | 50 / 100 / 200 | 350 | Critical hits from Arrow Towers also add 3% of their damage as Poison. |
| Toxic Exploitation | square | 2 | 150 / 300 | 450 | Vulnerable enemies hit by Poison gain 1 extra stack(s). |
| Charged Venom | hourglass | 1 | 1 | 1 | When an Arrow Tower is Charged, it will add an additional 10 stacks of Poison on its next shot. |
| Light Arrows | square | 3 | 100 / 250 / 500 | 850 | Raise the base fire rate of the Arrow Tower by 10%, but reduce its base damage by 5%. |
| Dancing Arrows | hourglass | 1 | 1 | 1 | When leveling up the Arrow Tower, it gains 20% increased base fire rate but loses 10% base damage. |

**Mark and Vulnerable** (4 nodes)

| Upgrade | Token | Max lvl | Cost per level | Total | Effect text (numbers = per level) |
|---|---|---|---|---|---|
| Mark | triangle | 1 | 20 | 20 | Click to apply Mark to a single enemy. Marked enemies become the priority target for all towers in range, and become Vulnerable. |
| Exploited Vulnerability | triangle | 6 | 25 / 50 / 100 / 200 / 400 / 800 | 1575 | Vulnerable enemies take an additional 5% damage. |
| Auto Mark | triangle | 1 | 50 | 50 | If no enemy is Marked at any point in time, the one closest to the Outhold will be marked automatically. |
| Unharmed Vulnerability | crown | 2 | 1 each | 2 | Unharmed Vulnerable enemies take an additional 50% damage. |

**Pulse Tower, slow and charge** (16 nodes)

| Upgrade | Token | Max lvl | Cost per level | Total | Effect text (numbers = per level) |
|---|---|---|---|---|---|
| Pulse Tower | star | 1 | 1 | 1 | Unlocks the Pulse Tower. It emits periodic pulses that applies Slow to all enemies within range. |
| Damage Link | star | 1 | 1 | 1 | When a Slowed enemy takes direct damage, there’s a 30% chance of also dealing 15% of it to all other enemies affected by Slow from the same source. This has reduced effect when damaging more than 10 targets. |
| Chains of Pain | triangle | 5 | 75 / 150 / 350 / 650 / 1250 | 2475 | Increase the linked damage by an additional 5%. |
| Shared Suffering | crown | 1 | 1 | 1 | Damage Link now works across all sources of Slow. |
| Exposing Slow | triangle | 5 | 50 / 100 / 200 / 400 / 800 | 1550 | Slowed enemies have a 5% chance of also becoming Vulnerable for the same duration. |
| Effectful Slow | triangle | 5 | 50 / 100 / 200 / 400 / 800 | 1550 | Raises the slowing effect of all Slows by 2%. |
| Lasting Slow | triangle | 4 | 100 / 200 / 300 / 400 | 1000 | Raises the duration of all Slows by 0.05 seconds. |
| Shackles of Time | hourglass | 2 | 1 each | 2 | Raises the duration of all Slows by an additional 0.15 seconds. |
| Pulse Rate | triangle | 3 | 25 / 75 / 200 | 300 | Raise the base fire rate of the Pulse Tower by 5%. |
| Charge Buff | star | 1 | 1 | 1 | The Pulse Tower’s pulse also Charges towers within range by 0.25 seconds. Other Pulse Towers cannot be charged. |
| Fast Charging | triangle | 3 | 200 / 400 / 800 | 1400 | Raise all Charge times by a 0.05 seconds. |
| Faster Charging | hourglass | 1 | 1 | 1 | Raise all Charge times by an additional 0.1 seconds. |
| Amped Up | square | 5 | 50 / 100 / 150 / 250 / 400 | 950 | When a tower is Charged, it will deal an additional 5% damage on its next shot. |
| Crippling Slow | square | 5 | 150 / 250 / 400 / 650 / 1000 | 2450 | Slowed enemies take an additional 2% damage. |
| Supercharged | crown | 1 | 1 | 1 | Charge bonuses can now stack up to 15 times. All stacks are consumed when the tower fires. |
| Pool of Decay | square | 3 | 50 / 100 / 150 | 300 | When any enemy is defeated there’s a 5% chance to create a Pool for 5 seconds. |

**Lightning Tower, shock and status spreading** (26 nodes)

| Upgrade | Token | Max lvl | Cost per level | Total | Effect text (numbers = per level) |
|---|---|---|---|---|---|
| Lightning Tower | star | 1 | 1 | 1 | Unlocks the Lightning Tower It fires a Lightning Strike at an enemy and jumps to 1 additional nearby enemy. Each jump reduces the damage by 30%. |
| Conducted Affliction | star | 1 | 1 | 1 | Lightning Strike has a 10% chance to spread any status effects from its first target to each enemy it jumps to. |
| Arc Extension | triangle | 3 | 25 / 250 / 500 | 775 | Raise the number of lightning jumps by 1. |
| Forked Lightning | square | 3 | 50 / 150 / 300 | 500 | Raise the number of jumps by an additional 1. |
| High-Voltage | triangle | 8 | 50 / 150 / 150 / 200 / 250 / 500 / 750 / 1000 | 3050 | Raise the Lightning Tower’s base damage by 5. |
| AC/DC | square | 8 | 50 / 75 / 100 / 200 / 500 / 750 / 1000 / 1500 | 4175 | Raise the Lightning Tower’s base damage by an additional 5. |
| Lightning Storm | triangle | 5 | 25 / 50 / 100 / 500 / 1000 | 1675 | Raise the Lightning Tower’s base fire rate by 10%. |
| Deadly Sparks | triangle | 6 | 100 / 200 / 400 / 800 / 1200 / 1600 | 4300 | Raise the Lightning Tower’s chance to deal a critical hit by 5%. |
| Energy Loop | square | 3 | 50 / 200 / 500 | 750 | When the Lightning Tower fires a critical hit, it Charges itself by 0.05 seconds. |
| Tesla Coil | hourglass | 1 | 1 | 1 | When a Lightning Tower is Charged, its Lightning Strike will jump an additional 1 time(s). |
| Tempest Rush | hourglass | 3 | 1 / 2 / 3 | 6 | Raise the Lightning Tower’s base fire rate by an additional 10%. |
| Overkill | square | 3 | 50 / 250 / 500 | 800 | When an enemy is defeated, a nearby enemy will get struck with 20% of the Overkill damage. Dying from Overkill damage won’t trigger this effect. |
| Overkill Damage | crown | 2 | 1 each | 2 | Raise the Overkill damage by an additional 20%. |
| Killing Spree | square | 2 | 250 / 500 | 750 | Add a 10% chance for Overkill to trigger again when an enemy is defeated by Overkill damage. |
| Sustained Current | triangle | 3 | 100 / 250 / 1000 | 1350 | Reduces the damage loss per jump by 10%. |
| Chain Surge | square | 3 | 250 / 500 / 750 | 1500 | When hitting an Accelerated enemy, Lightning Strike has a 5% chance to not consume a jump. This effect can trigger up to 10 times per cast. |
| Efficient Current | crown | 2 | 1 each | 2 | When hitting an Accelerated enemy, Lightning Strike has an additional 10% chance to not consume a jump. |
| Shock Therapy | triangle | 1 | 200 | 200 | The first enemy struck by Lightning Strike is afflicted with the Shock status. Upon accumulating 5 Shocks, the target Discharges. On Discharge, the target is Stunned for 0.75 seconds. Each subsequent Discharge on the same enemy increases the number of required Shocks. |
| Aftershock | square | 3 | 100 / 250 / 500 | 850 | Deal 10% increased damage to Stunned enemies. |
| Devastation | crown | 2 | 1 each | 2 | Deal an additional 25% increased damage to Stunned enemies. |
| Lingering Shock | triangle | 2 | 100 / 250 | 350 | Increase the Stun duration by 0.5 seconds. |
| Echoing Shock | hourglass | 1 | 1 | 1 | Increase the Stun duration by an additional 0.5 seconds. |
| Arc Flash | crown | 1 | 1 | 1 | When a Burning enemy is Discharged it will Combust for up to 50 ticks. |
| Extended Arcs | square | 3 | 50 / 100 / 200 | 350 | Increases the maximum jump range of Lightning Strike by 20%. |
| Painful Malaise | square | 3 | 50 / 200 / 400 | 650 | Enemies take 1% extra damage for each unique status effect on them. |
| Viral Spread | crown | 2 | 1 each | 2 | Enemies take an additional 1% extra damage for each unique status effect on them. |

**Fire Tower and burn** (20 nodes)

| Upgrade | Token | Max lvl | Cost per level | Total | Effect text (numbers = per level) |
|---|---|---|---|---|---|
| Intensified Flame | triangle | 6 | 50 / 100 / 200 / 300 / 500 / 750 | 1900 | Increase all Burn damage by 25%. |
| Scorch Force | triangle | 5 | 25 / 50 / 100 / 200 / 500 | 875 | Increase the Fire Tower's Burn damage by 2. |
| Concentrated Fire | triangle | 5 | 100 / 150 / 200 / 250 / 300 | 1000 | If the Fire Tower hits only one target, the Burn deals an additional 30% damage to that enemy. |
| Blazing Wrath | square | 5 | 50 / 150 / 300 / 500 / 750 | 1750 | Increase all Burn damage by an additional 10%. |
| Focused Fire | square | 3 | 50 / 200 / 400 | 650 | Increase Burn damage by 20%, but reduce the tick rate by 15%. |
| Lingering Flames | triangle | 5 | 50 / 100 / 250 / 400 / 1000 | 1800 | All Burns last for 1 additional tick(s). |
| Lasting Embers | crown | 3 | 1 each | 3 | All Burns last for an additional 2 tick(s). |
| Third-Degree Burn | star | 1 | 1 | 1 | Burn ticks now have a 5% chance to deal a critical hit. |
| Fourth-Degree Burn | square | 3 | 50 / 200 / 400 | 650 | Increase the chance for Burn ticks to deal a critical hit by 5%. |
| Stacked Heat | square | 3 | 100 / 200 / 400 | 700 | Add another 5% of the Burn's damage when applying it to an already burning enemy. |
| Burn Spreading | star | 1 | 1 | 1 | On each Burn tick, there is a 7.5% chance to spread the effect to the nearest enemy not already burning. |
| Wildfire | square | 2 | 50 / 250 | 300 | Raise the Burn spread chance by 2.5%. |
| Fire Feeds Fire | crown | 1 | 1 | 1 | The Burn can now also spread to enemies that are already burning. |
| Burning Coals | square | 2 | 50 / 150 | 200 | Enemies that enter a Pool are afflicted with Burn, taking 10 damage per tick. |
| Molten Lava | crown | 2 | 1 each | 2 | Burns applied from Pools deal an additional 10 damage per tick. |
| Accelerated Burn | square | 4 | 50 / 200 / 400 / 800 | 1450 | Increase the rate of Burn ticks by 25% on Accelerated enemies and Runners. |
| Ignition Rush | hourglass | 2 | 1 each | 2 | Increase the rate of Burn ticks by an additional 50% on Accelerated enemies and Runners. |
| Searing Frenzy | hourglass | 3 | 1 each | 3 | Increase the rate of Burn ticks by 15%. |
| Stoked Fire | square | 1 | 150 | 150 | Critical hits against burning enemies apply an extra Burn tick. |
| Fire Tower | star | 1 | 1 | 1 | Unlocks the Fire Tower. The tower applies Burn to nearby enemies, dealing damage over 3 ticks. When Burn is applied to an enemy that’s already burning, it extends the effect by one tick and adds 10% of its damage to it. |

**Explosions** (18 nodes)

| Upgrade | Token | Max lvl | Cost per level | Total | Effect text (numbers = per level) |
|---|---|---|---|---|---|
| Bomb Brigade | star | 1 | 1 | 1 | Spawned Grunts have a 25% chance to become Explosive Grunts. When defeated, they Explode, dealing 15% of the defeating hit’s damage to all nearby enemies. |
| Explosive Recruitment | triangle | 3 | 25 / 150 / 500 | 675 | Raise the chance for Explosive Grunts to spawn by 5%. |
| Volatile Vanguard | hourglass | 2 | 1 each | 2 | Spawned Runners and Leapers have a 15% chance to become Explosive. |
| Detonation Power | triangle | 7 | 30 / 90 / 220 / 450 / 1000 / 1500 / 2000 | 5290 | Raise all Explosion damage by 20%. |
| Armageddon | square | 5 | 50 / 100 / 150 / 250 / 400 | 950 | Raise all Explosion damage by another 20%. |
| Boss Bombardment | triangle | 3 | 50 / 250 / 750 | 1050 | Bosses have a 5% chance to trigger an Explosion when hit with direct damage, dealing 100% of the triggering hit’s damage. |
| Elite Explosions | triangle | 3 | 50 / 250 / 750 | 1050 | Elites have a 5% chance to trigger an Explosion when hit with direct damage, dealing 50% of the triggering hit’s damage. |
| Boss Blaster | square | 3 | 50 / 100 / 150 | 300 | Increase the chance for bosses to trigger an Explosion by 5%. |
| Elite Extinction | square | 3 | 50 / 100 / 150 | 300 | Increase the chance for elites to trigger an Explosion by 5%. |
| Chainblast | star | 1 | 1 | 1 | Explosions have a 5% chance to launch a Fireball. Each Fireball applies Burn to enemies it hits, dealing 10% of the explosion’s damage per tick. At the end of its path, the Fireball also Explodes for 10% of the initial explosion's damage. |
| Blast Kindling | triangle | 5 | 150 / 300 / 500 / 1000 / 1500 | 3450 | Raise the chance for a Fireball to launch by 3%. |
| Fiery Fury | square | 5 | 50 / 125 / 250 / 375 / 500 | 1300 | Raise the Burn damage caused by all Fireballs by 20%. |
| Pyroburst | square | 5 | 50 / 125 / 250 / 375 / 500 | 1300 | Raise the Explosion damage caused by all Fireballs by 20%. |
| Double Ignition | crown | 1 | 1 | 1 | Add a 25% chance for an additional Fireball to launch when an Explosive enemy is defeated. |
| Bigger Bombs | square | 5 | 50 / 200 / 400 / 800 / 1500 | 2950 | Increase the size of Explosions by 10%. |
| Nuclear Fission | square | 4 | 75 / 150 / 300 / 750 | 1275 | Towers hit by Explosions will Charge by 0.15 seconds. |
| Reactor Surge | hourglass | 2 | 1 each | 2 | Raise the amount towers are Charged by Explosions by an additional 0.15 seconds. |
| Nuclear Waste | square | 3 | 50 / 150 / 300 | 500 | Explosions have a 5% chance to create a Pool. |

**Bank Tower** (11 nodes)

| Upgrade | Token | Max lvl | Cost per level | Total | Effect text (numbers = per level) |
|---|---|---|---|---|---|
| Bank Tower | star | 1 | 1 | 1 | Unlocks the Bank Tower. Enemies passing through its path have a 25% chance to drop Coins. Larger enemies drop more Coins. The Bank Tower transfers all of its Enchants to the Coin Cannon. |
| Risk Adjustment | triangle | 5 | 25 / 50 / 100 / 200 / 400 | 775 | Raise the Bank Tower’s chance to drop Coins by an additional 10%. |
| Liquid Assets | square | 1 | 250 | 250 | The Bank Tower's path is now considered to be a Pool. |
| Token Tariff | square | 1 | 100 | 100 | The Bank Tower now also awards one Token from each passing enemy. |
| Tariff Hike | crown | 1 | 1 | 1 | Earn one additional Token from each passing enemy. |
| Death and Taxes | star | 1 | 1 | 1 | Enemies passing the Bank Tower will be damaged 1.5% of their max health or 25, whichever is greater. |
| Capital Punishment | square | 2 | 50 / 250 | 300 | Enemies passing the Bank Tower will be damaged an additional 0.5% of their max health. |
| Speeding Ticket | hourglass | 1 | 2 | 2 | Accelerated enemies drop an additional 1 coin(s) when passing through the Bank Tower’s path. |
| Cash Cow | crown | 2 | 1 / 2 | 3 | Raise the number of coins you get when enemies cross the Bank Tower’s path by 1. |
| Cheap Shot | triangle | 2 | 500 / 750 | 1250 | Enemies passing through the Bank Tower’s path have a 50% chance to become Vulnerable for 1 seconds. |
| Debt Spiral | triangle | 3 | 250 / 500 / 750 | 1500 | Raise the duration of the Vulnerability applied by the Bank Tower by 1 seconds. |

**Coin Cannon** (9 nodes)

| Upgrade | Token | Max lvl | Cost per level | Total | Effect text (numbers = per level) |
|---|---|---|---|---|---|
| Coin Cannon | star | 1 | 1 | 1 | Unlocks the Coin Cannon ability. Hold Right Mouse Button to fire a Coin at an enemy, dealing 20-30 (25 +/-20%) damage and consuming the coin. |
| Auto Shoot | crown | 1 | 1 | 1 | The Coin Cannon shoots automatically at the Marked enemy. This can be toggled on and off during a run in the bottom right corner. |
| Hard Currency | triangle | 10 | 100 / 200 / 300 / 400 / 500 / 600 / 700 / 800 / 900 / 1000 | 5500 | Raise the Coin Cannon’s base damage by 5. |
| Solid Assets | square | 5 | 50 / 100 / 200 / 400 / 800 | 1550 | Raise the Coin Cannon’s base damage by an additional 5. |
| Cannon Fire Rate | hourglass | 2 | 1 / 2 | 3 | Raise the Coin Cannon’s base fire rate by 15%. |
| Cashback | crown | 1 | 1 | 1 | Each coin spent by the Coin Cannon has a 25% chance to be reimbursed. |
| Lucky Shot | triangle | 3 | 100 / 200 / 400 | 700 | Raise the Coin Cannon’s chance to deal a critical hit by 10%. |
| Coin Blaster | triangle | 2 | 500 / 1500 | 2000 | Raise the base damage of the Coin Cannon by 50%, but increases the cost of each shot by 1 Coins. |
| Coin Artillery | square | 2 | 250 / 500 | 750 | Raise the base damage of the Coin Cannon by another 50%, at an additonal 1 Coins cost of each shot. |

**Outhold (core)** (15 nodes)

| Upgrade | Token | Max lvl | Cost per level | Total | Effect text (numbers = per level) |
|---|---|---|---|---|---|
| Reinforced Defenses | triangle | 5 | 5 / 30 / 75 / 150 / 300 | 560 | Raise the Max Health of the Outhold by 1. You can view its current health by hovering over it. |
| Fortified Defenses | hourglass | 3 | 1 each | 3 | Raise the Max Health of the Outhold by an additional 10. |
| Unbreakable Defenses | square | 4 | 50 / 100 / 150 / 200 | 500 | Raise the Max Health of the Outhold by an additional 3. |
| Burning Vengeance | star | 1 | 1 | 1 | When the Outhold is damaged, it unleashes a fiery pulse, applying Burn to all enemies within range. This effect can trigger at most once every 3 seconds. |
| Last Stand | triangle | 3 | 100 / 250 / 600 | 950 | Raise all base damage by 0.25% for each point of damage the Outhold has taken. |
| Searing Pain | square | 5 | 50 / 100 / 150 / 200 / 250 | 750 | Raise the Burn damage inflicted by the pulse by 20%. |
| Expanding Flames | square | 5 | 50 / 100 / 150 / 200 / 250 | 750 | Increase the range of the pulse by 20%. |
| Disintegration Station | crown | 1 | 1 | 1 | The pulse also triggers a Combust for up to 15 ticks on all Burning enemies in range. |
| Ashes to Riches | triangle | 1 | 100 | 100 | Enemies that damage the Outhold now grant Tokens upon death, as if you had defeated them normally. |
| Reclaimed Losses | triangle | 2 | 100 / 400 | 500 | Enemies that damage the Outhold now drop 50% of their Coins upon death, as if you had defeated them normally. |
| Early Bird Gets the Burn | crown | 1 | 1 | 1 | The first enemy of each wave is afflicted with Burn, dealing tick damage equal to 0.25% of the max health on bosses and 25% on all other enemies. |
| Rallying Cry | square | 5 | 50 / 100 / 150 / 200 / 250 | 750 | When the Outhold is damaged, it Charges all towers by 0.1 seconds. |
| Battle Hymn | hourglass | 1 | 1 | 1 | Increase the Charge amount by another 0.25 seconds. |
| Emergency Repairs | crown | 1 | 1 | 1 | You can now pay Coins to heal the Outhold for 3. The cost increases by 100% after every heal. |
| Enhanced Repairs | square | 2 | 50 / 150 | 200 | The heal restores an additional 1 health. |

**Economy, tokens, early waves, demolish** (20 nodes)

| Upgrade | Token | Max lvl | Cost per level | Total | Effect text (numbers = per level) |
|---|---|---|---|---|---|
| Coin Bank | triangle | 5 | 3 / 10 / 20 / 40 / 100 | 173 | Raise the number of Coins that you start each run with by 5. |
| Coin Vault | square | 5 | 50 / 100 / 150 / 200 / 250 | 750 | Raise the number of Coins that you start each run with by an additional 10. |
| Coin Converter | triangle | 5 | 10 / 100 / 200 / 400 / 800 | 1510 | At the end of a successful run, 10% of your unspent Coins are converted into Tokens. |
| Coin Drops | star | 1 | 1 | 1 | Defeated enemies drop an additional Coin. |
| Early Coins | triangle | 5 | 50 / 100 / 200 / 400 / 800 | 1550 | Raise the early spawn Coin bonus by an additional 5%. |
| Early Charge | square | 5 | 50 / 100 / 150 / 200 / 250 | 750 | Charge all towers by 0.5 seconds when triggering an Early Spawn. |
| First Strike | hourglass | 1 | 1 | 1 | Charge all towers by an additional 1.5 seconds when triggering an Early Spawn. |
| Accelerated Tokens | square | 2 | 100 / 200 | 300 | Accelerated enemies drop 25% more Tokens when defeated. |
| Bonus Tokens | triangle | 5 | 15 / 30 / 50 / 75 / 115 | 285 | Raise the number of Tokens earned from defeated enemies by 10%. |
| Tactical Demolition | triangle | 1 | 250 | 250 | Towers can now be Demolished during an active wave. |
| Buyback Program | triangle | 5 | 100 / 200 / 300 / 400 / 500 | 1500 | When Demolishing a tower that has already participated in a wave, you recover an additional 5% of its cost. |
| Refurbished Riches | crown | 1 | 1 | 1 | When Demolishing a tower that has already participated in a wave, you recover an additional 25% of its cost. |
| Bombastic Bankruptcy | square | 5 | 50 / 100 / 150 / 200 / 250 | 750 | Gain the option to Explode a tower instead of refunding it. The explosion deals 200% of the tower’s refund value as damage to nearby enemies. |
| Golden Arrows | triangle | 5 | 50 / 75 / 125 / 200 / 350 | 800 | Each Arrow Tower attack has a 5% chance to drop a Coin when it damages an enemy. |
| Capital Pains | square | 3 | 50 / 200 / 400 | 650 | Raise all base damage dealt by 0.05% per unspent Coin, up to a maximum of 30%. |
| The Rich Get Richer | square | 3 | 100 / 300 / 500 | 900 | Earn a 5% interest on your unspent Coins after completing each wave. |
| Earned Mastery | square | 3 | 250 / 500 / 750 | 1500 | When a tower defeats an enemy, its next level up Coin cost is reduced by 0.5%. |
| Uncapped Upside | crown | 1 | 1 | 1 | Remove the max level cap on the Arrow Tower, Lightning Tower and Fire Tower. |
| Boss Yield | triangle | 1 | 50 | 50 | Bosses drop Coins every time their health is reduced by 10%. |
| Greater Yield | triangle | 3 | 100 / 200 / 300 | 600 | Raise the Coins gained from damaging bosses by 20%. |

### Inferences

- One clean first pass through the ten Normal levels pays about 4,300 triangles and 5,700 squares, which is 6% and 11% of the tree. Adding one Prestige pass brings the totals to about 13,700 and 24,600 (20% and 46%). The rest has to come from repeats and from the income multipliers (Bonus Tokens +50%, Accelerated Tokens +50%, Token Tariff, Coin Converter). The late-game screenshot — more than 80,000 triangles and 91,000 squares collected in under six hours — shows how strong those multipliers and replays are in practice.
- The scarce currencies are the real build budget. During the campaign a player owns at most 10 stars, 9 hourglasses and 9 crowns, against 19, 36 and 36 worth of nodes, and five of the star nodes are the tower and cannon unlocks. With free refunds this forces a choice of which towers and keystones to field on each level, and the endgame goals are what finally let a player own everything.
- Supply equals demand for stars, hourglasses and crowns (19, 36, 36 in v1.0.6). Completing every goal is therefore the same act as completing the tree — one clear "100%" target and no leftover currency. Since v1.1.3 Endless goals also pay crowns and hourglasses (one result screen shows 1 crown and 2 hourglasses), so this equality may no longer hold; whether new nodes were added to absorb them is unknown.
- The four damage branches cost about the same to max (roughly 9,500–11,700 triangles each for Arrow, Lightning and Explosions), so no branch is cheaper to finish; the Arrow branch simply has the most nodes (35) and the most squares (13,350).
- Milestones keyed to lifetime totals mean quality-of-life features (Auto Level at 1,250, Auto Collect at 5,000) can never be lost to a respec, while everything else can be refunded. That separation is what makes free respec safe.
- Per-level token multipliers steer farming: Level 4 (×3 triangles) and Level 5 (×4) are the triangle farms, and from Level 7 on every enemy pays squares, which is when the second currency takes over.

### Gaps

- The tree as it stands after v1.1.3–v1.1.8: no patch note mentions new upgrades, but the node count was verified only in the v1.0.6 data and was not counted on a screenshot.
- Tokens awarded by Endless goals and Artifact Levels (added in v1.1.3): not found, apart from one Endless result screen that shows "crown 1, hourglass 2" as rewards.
- The spatial layout of the tree (which branch sits where): not extracted; the screenshots show it.
- Total playtime to 100%: only anecdotes (5 h 50 min with the endgame mostly done; 4 h 53 min at 72%).

## 7. Goals and modes: Time Trial, Build Specialization, Prestige, Token Limit, Endless, and the per-level multipliers

### Takeaway

Every level card has up to five goals: Level Completion (1 star), Time Trial (1 hourglass), Build Specialization (1 crown; a different build-specific task on each level), and after Level 10 is beaten Prestige Mode (1 star; ×85 to ×1,080 enemy health) and Token Limit (3 crowns and 3 hourglasses; win with a capped number of spent tokens and artifacts). Since v1.1.3 there is also Endless Mode on levels 1–9 with its own token limits, plus five Artifact Levels.

### Cited Findings

- **[SCREEN]** The Level 1 card lists "Multipliers: Tokens 1.00x, Enemy Health 0.80x" and the goals Level Completion, Time Trial ("less than 30 seconds") and Build Specialization ("Deal at least 300 damage in a single hit.") (`sys_store_ss5.jpg`) — [Steam store page](https://store.steampowered.com/app/3767740/Outhold/)
- **[SCREEN]** A launch-day screenshot of the same card shows the Time Trial as "less than 35 seconds" and two locked goal slots (`sys_levelcard_goals_tman.jpg`) — [Steam forum, 12 Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/792200576013322190/)
- **Conflict.** Level 1 Time Trial: 30 s on the store screenshot, 35 s on the launch-day screenshot and in the v1.0.6 data. The store image appears to come from an earlier build — [Steam store page](https://store.steampowered.com/app/3767740/Outhold/)
- **[DEV]** Goals 4 and 5 unlock late: "You get them after beating level 10" — [Steam forum, developer reply](https://steamcommunity.com/app/3767740/discussions/0/695374430750148442/)
- **[DATA 1.0.6]** Endgame text: "You now have access to two new challenge types on levels 1-9, which will allow you to earn the remaining tokens and max out the upgrade tree." — [web demo pack v1.0.6: English localisation](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Per-level goals in Normal mode (table below). Time Trial, Build Specialization and Token Limit run only in Normal mode. Each reward is paid once — [web demo pack v1.0.6: gameplay/level/levels.gd, gameplay/challenges/](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

| Level | Time Trial | Build Specialization (and complete the level) | Token Limit: max spent triangles / squares / stars / hourglasses / crowns / artifacts |
|---|---|---|---|
| 1 | 35 s | Deal at least 300 damage in a single hit | 100 / 0 / 0 / 0 / 0 / 0 |
| 2 | 55 s | Deal no damage with towers (pre-v1.1.3 rule) | 1,000 / 0 / 1 / 1 / 0 / 0 |
| 3 | 100 s | Deal at least 50,000 burn damage (pre-v1.1.3 value) | 3,500 / 0 / 2 / 1 / 1 / 0 |
| 4 | 75 s | Finish with at least 500 coins left | 7,500 / 100 / 3 / 2 / 2 / 0 |
| 5 | 130 s | One Lightning Strike with at least 15 jumps | 12,500 / 400 / 4 / 3 / 3 / 1 |
| 6 | 110 s | At least 300 Poison stacks on one enemy | 17,500 / 650 / 5 / 4 / 4 / 2 |
| 7 | 135 s | Let the Outhold take at least 50 damage | 20,000 / 1,500 / 6 / 5 / 5 / 2 |
| 8 | 135 s | Deal at least 175,000 explosion damage | 25,000 / 2,500 / 7 / 6 / 6 / 3 |
| 9 | 300 s | Deal at least 25,000 damage in a single hit | 30,000 / 6,500 / 8 / 7 / 7 / 4 |
| 10 | none | none | none (and no Prestige) |

- **[DEV]** v1.1.3 changed two of these: Level 2 became "Complete the level without dealing any damage with Arrow Towers" and Level 3's burn requirement dropped "from 50k to 40k" — [Steam news v1.1.3](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1826362059929818)
- **[DEV]** v1.0.4 reduced the Level 8 explosion goal "from 250k to 175k, to account for the removal of explosion damage in Combust" — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **[SCREEN]** The Level 3 HUD shows the timer "100 / 100s" and the crown counter "0 / 50000" (`sys_store_ss3.jpg`), matching the table — [Steam store page](https://store.steampowered.com/app/3767740/Outhold/)
- **[DATA 1.0.6]** Time Trial rule: a timer starts with the level and the goal fails once whole elapsed seconds exceed the limit; the reward is 1 hourglass. The milestone that enables it needs 500 lifetime triangles — [web demo pack v1.0.6: gameplay/challenges/time_challenge.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** The build challenges were introduced in v0.1.0 as "a unique objective to complete in each level" — [Steam news v0.1.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1809869179995992)
- **[PLAYER]** How players meet them: Level 2 "Coin cannon and bank towers (without pool dmg) are fine"; Level 4 "Do not use Auto-level here"; Level 6 "it's easy to kill everything too fast"; Level 7 take every health upgrade to reach 50, let the 50 one-damage enemies of wave 1 through and heal once; Level 9 "Heavy arrows with explosives" — [Steam guide "Build Specialization", Jan 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3648318822)
- **[DATA 1.0.6]** Prestige Mode (internal name HARD): text "Defeat the final wave of the level on Prestige Mode. Find out how broken your build truly is!"; levels unlock in order ("Unlock by completing Prestige Mode on previous levels"); first clear pays 1 star; enemy health and token multipliers as in sections 4 and 6; Outhold damage ×5 — [web demo pack v1.0.6: gameplay/level/levels.gd, English localisation](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DATA 1.0.6]** Token Limit rule: "Complete the level without exceeding the given number of tokens and artifacts." The check compares the tokens currently spent in the tree, per currency, and the number of unlocked artifacts with the limits in the table. Reward on every level: 3 crowns and 3 hourglasses — [web demo pack v1.0.6: gameplay/challenges/token_limit_challenge.gd, gameplay/level/levels.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[SCREEN]** A Token Limit Level 1 build shows "100 / 38415" triangles spent and zero of everything else, with two Arrow Towers on the field (`sys_tokenlimit_L1_tree_castorr.png`, `sys_tokenlimit_L1_towers_castorr.png`) — [Steam guide "Token Limit - The easy way", Jan 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3637000969)
- **Conflict.** On 14 Dec 2025 a player wrote of a "50 points limit" on endgame Level 1, while the v1.0.6 data and the January 2026 screenshot show 100. The limit may have been raised by v1.0.2, which "reduced the difficulty across the board of the endgame content"; no patch note gives the number — [Steam forum, 14 Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/792200849038286444/)
- **[DEV]** v1.1.8 (13 Apr 2026) fixed "a bug where Star Tokens were being inadvertently awarded for completing Token Limit challenges" — [Steam news v1.1.8](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1829528821314809)
- **[DEV]** Endless Mode (v1.1.3, 9 Mar 2026): available "after beating the game and unlocking the endgame"; "an endless version of level 1-9" with leaderboards; "Each level will have their own token limit (with no limit on level 9)"; coins can "unlock additional build slots on any tile" — [Steam news, 2 Mar 2026](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1825727806717592)
- **[DEV]** Endless card of Level 8: game mode "Endless — Unlimited waves with increasing difficulty", goal "Level Completion: Complete 20 waves", requirements "Spent / Max" of 30,000 triangles, 8,000 squares, 15 stars, 8 hourglasses, 8 crowns and 5 artifacts (greyed out because the "Unrestricted Endless" checkbox is ticked), and a "Waves completed" leaderboard (`sys_patch115_unrestricted_endless_card.png`) — [Steam news v1.1.5](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1826992588595488)
- **[DEV]** v1.1.5 (13 Mar 2026): "Unrestricted Endless" for levels 1–8 "without any token limits, with separate enemy scaling and leaderboards"; the Level 2 Endless limit rose "from 1000 triangle tokens to 2500" — [Steam news v1.1.5](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1826992588595488)
- **[PLAYER]** Level 2 Endless "requires a maximum of 2 golden upgrades" (stars) — [Steam guide "Endless Guide", comment of Sep 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3727495873)
- **[PLAYER]** An Endless Level 9 run ended at wave 55 against "a 2B health boss"; "Around wave 50 the bosses have 1B+ health"; highest tower "level 22" (after the v1.1.4 changes) — [Steam guide "Endless Guide", 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3727495873)
- **[SCREEN]** The result screen of that run ("54 Waves Completed") lists more than 6,200 defeated enemies and "Total Rewards" of 0 triangles, 1 crown and 2 hourglasses, so Endless kills paid no farmable tokens there and the mode paid a small one-time reward (`sys_endless_L9_stats_phoenix.png`) — [Steam guide "Endless Guide", 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3727495873)
- **[PLAYER]** The same guide treats "Wave 20" as the Endless challenge on every level ("Completing the Endless challenges (Wave 20)") — [Steam guide "Endless Guide", 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3727495873)
- **[DEV]** Speedrun mode (v0.1.0): a setting that tracks total playtime per save with leaderboards for "fastest initial completion time of each level" — [Steam news v0.1.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1809869179995992)
- **[DEV]** The "Speedrunner" achievement (finish the game in under 2 hours) was removed on 14 Dec 2025 because it went "against the spirit of incremental games" — [Steam news, 14 Dec 2025](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592130943)
- **[DATA 1.0.6]** Other achievement goals in the game text: "Undying" — complete the entire game without losing more than 3 times; "Pivot!" — refund all your upgrades — [web demo pack v1.0.6: English localisation](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

### Inferences

- The nine Build Specialization tasks are a guided tour of the tree: crit burst, Coin Cannon or non-Arrow play, burn, saving coins, lightning chains, poison, tanking with Outhold health, explosions, and a 25,000-point single hit. Each one makes the player respec into an archetype they might otherwise skip, which is the game's main anti-favourite device — and the v1.1.3 change of Level 2 to "no Arrow Tower damage" aims it squarely at the favourite.
- Time limits roughly track level size (35 s for 39 enemies, 300 s for Level 9), and the only way to beat them is to call waves early, so the Time Trial is really an "overkill" test: the build must be strong enough to stack waves.
- Token Limit inverts progression: the limits climb from 100 triangles to 30,000 triangles plus 6,500 squares across levels 1–9, replaying the campaign's power curve with a fixed budget. It turns free respec into a puzzle mode, which is exactly what some players disliked (section 9).
- Prestige reuses the same nine maps and wave lists with new multipliers and pays more tokens, so the endgame cost the developer numbers, not content.
- Endless needed its own token limits per level and, within four days, cost scaling, an early-wave cap and a second "unrestricted" variant. An endless mode stress-tests every uncapped formula in the game.

### Gaps

- Endless token limits for levels other than Level 2 (2,500 triangles; 2 stars by a player's claim) and Level 8 (the card above): not found.
- Endless goal per level: "Complete 20 waves" is shown by the developer for Level 8 only (a player guide uses wave 20 for all levels). The reward rule for Endless goals: not found; one result screen shows 1 crown and 2 hourglasses.
- Endless health and spawn scaling formulas: not found.
- Artifact Level rules and star requirements: not found (one player report of "10" for the second).
- Whether Time Trial limits changed after v1.0.6: no patch note says so.

## 8. Balance history: every patch that changed balance, difficulty, levels, towers or economy

### Takeaway

The post-launch history is short and has a clear direction: within a week the developer lowered endgame difficulty (v1.0.2), removed "anti-synergy" upgrades and raised upgrade caps so that farming always helps (v1.0.4), trimmed two effects that the change made too strong (v1.0.5), and then in March 2026 added Endless Mode and had to add cost scaling the next day (v1.1.4). No tower was directly nerfed after launch; the last balance-relevant patch is v1.1.5 (13 Mar 2026) and the last patch of any kind is v1.1.8 (13 Apr 2026).

### Cited Findings

- **[DEV]** 28 May 2025, itch update 0.0.3: Cannon Damage upgrade raised "to 10 per level, up from 5" — [itch devlog 0.0.3](https://tellusgames.itch.io/outhold/devlog/954501/update-003)
- **[DEV]** 30 May 2025, itch update 0.0.4: Early Spawn cost changed "to 50 green tokens (was 1 star token)"; upgrades unlocked by time challenges now "each have 3 levels" — [itch devlog 0.0.4](https://tellusgames.itch.io/outhold/devlog/955993/update-004)
- **[DEV]** 4 Jun 2025, v0.0.6: Auto Level toggle; "Level 2 has been tuned down to be slightly easier, while Level 3 has been made slightly harder"; Explosive Chance and Explosive Damage costs reduced; new "Explosive Bosses" upgrade "to make the explosive branch more viable against bosses"; Tower Fire Rate +5% per spent time token (was 3%); Arrow Multishot now reduces fire rate by 35%; Time Challenge moved earlier in the tree so that "more people explore this part" — [Steam news v0.0.6](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1801617199358621)
- **[DEV]** 27 Jun 2025, reply to a player who reported an "income ramp" that broke the unlock curve: "We will be doing quite a bit of rebalancing as we work on the full game!" — [Steam forum, developer reply](https://steamcommunity.com/app/3767740/discussions/0/599656378433379991/)
- **[DEV]** 3 Sep 2025, v0.1.0: tree redesigned with Milestone Upgrades; build challenges; speedrun mode and leaderboards; Early Spawn reworked; Vulnerability status; Burn archetype; Bank Tower; Slow Tower renamed Pulse Tower with new branches; Runner elite and boss; anonymous gameplay telemetry "to help us balance the game"; all saves reset — [Steam news v0.1.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1809869179995992)
- **[DEV]** 3 Sep 2025, v0.1.1: Level 2 build challenge made completable; maximum basic tokens raised to 20,000 — [Steam news v0.1.1](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1809869180000228)
- **[DEV]** 30 Sep 2025, v0.2.0: Fire and Lightning Towers and their upgrades; "Rebalanced a number of upgrades, and added new ones to existing builds"; arrows avoid overkill; leaderboards reset — [Steam news v0.2.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1811772772409138)
- **[DEV]** 7 Oct 2025, v0.2.1: the 20,000-token limit removed; Aftershock re-parented under Lingering Shock — [Steam news v0.2.1](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1811772772634573)
- **[DEV]** 13 Oct 2025, v0.2.2: fixes for upgrades that did nothing or dealt wrong damage (Rain of Arrows, Multi-Multicrit, Explosive Burn); Shift multi-level in the tree — [Steam news v0.2.2](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1813041031330639)
- **[DEV]** 28 Nov 2025, v0.9.4: end-of-level damage breakdown by damage type and tower; per-tower damage in the tooltip; Build Sets; the post notes it "doesn't cover all the tweaks we've made over the past two months" — [Steam news v0.9.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1817483467039353)
- **[DEV]** 10 Dec 2025, v1.0.0: Bank Tower level 3 costs more; additional Bank Towers cost more; demo carry-over capped at 10,000 triangles — [Steam news v1.0.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592120275)
- **[DEV]** 12 Dec 2025: release, described as "4-5+ hours of gameplay, a big skill tree to explore and powerful synergies to discover" — [Steam news, release post](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592127546)
- **[DEV]** 13 Dec 2025, v1.0.1: save-transfer fixes only, no balance change — [Steam news v1.0.1](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592129366)
- **[DEV]** 14 Dec 2025: Speedrunner achievement removed; 20,000 copies sold in under 48 hours — [Steam news, 14 Dec 2025](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592130943)
- **[DEV]** 15 Dec 2025, v1.0.2 "Endgame Balance". Reason: feedback "on the endgame content being too much of a puzzle and not allowing for a large variety of builds". Changes: endgame difficulty reduced "across the board"; Levels 5 and 6 made easier "to better smooth out the progression curve"; "Big Game Hunter" reworked from "targets enemies with the most health" to +10% crit chance against unharmed enemies "since its utility was questionable at best" — [Steam news v1.0.2](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592133879)
- **[DEV]** 16 Dec 2025, v1.0.3: bug fixes only (tooltip costs, Token Limit shown active when requirements were not met) — [Steam news v1.0.3](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592135774)
- **[DEV]** 18 Dec 2025, v1.0.4 "Balance". Stated problem 1: players "unable to progress after having maxed out all available upgrades"; answer: higher max levels on eight core upgrades, more build slots and more pre-enchanted slots on Levels 4–10. Stated problem 2: upgrades that are "anti-synergies" and "could end up ruining your build"; answer: Combust no longer consumes ticks and its explosion is gone, burn stacks by default — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **[DEV]** v1.0.4 changelog details: Chainblast triggers from all explosions; the old "Burn Stacking" star upgrade now lets burn ticks crit; Multi-Combust "up to 5 ticks"; Disintegration Station "up to 15 ticks on all enemies hit by the fiery pulse"; Arc Flash "up to 100 ticks"; "Combustion Power" removed; burn above 1,000 per tick reduced; Light Arrows −5% damage per level (was −10%); Dancing Arrows moved down the poison branch, costs an hourglass, +20% fire rate per tower level for −10% damage; Reactor Surge capped at 2 levels of 0.15 s (was 0.1 s); Level 8 goal 250k → 175k; Level 7 boss health and speed reduced — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **[DEV]** v1.0.4 design statement: the goal is "an incremental-style game but with more strategic choices than what you would usually expect"; some players "would rather have a more classical incremental game where continued power growth is guaranteed no matter which choices they make" — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **[DEV]** 19 Dec 2025, v1.0.5, for "things that got a little too overpowered with our latest update": frostfire slow on Ice-enchanted Fire Towers 40% → 15%; burn stacking starts at 10% (was 15%); one more level of Stacked Heat; Level 3 build challenge no longer counts overkill damage — [Steam news v1.0.5](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365096769)
- **[DEV]** 19 Dec 2025: 50,000 copies; the game was "intended … to be a short and sweet experience"; ideas for "more levels, upgrades, and even new towers" and other modes, as a free update — [Steam news, 19 Dec 2025](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365095143)
- **[DEV]** 14 Jan 2026, v1.0.6: bug fixes only (rewound enemies stuck, Mark glitch) — [Steam news v1.0.6](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1821922921810758)
- **[DEV]** 9 Mar 2026, v1.1.3: Endless Mode; 5 Artifact Levels; 3 save slots; Level 2 build challenge changed to no Arrow Tower damage; Level 3 burn goal 50k → 40k; Auto Shoot targets the frontmost enemy if nothing is Marked; mobile release at $3.99 with the same content — [Steam news v1.1.3](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1826362059929818)
- **[DEV]** 10 Mar 2026, v1.1.4 "Endless Balance", "so that towers don't completely outscale the difficulty of the enemies": enemy health multiplier scales faster after wave 30; only one early wave ahead of completed waves; accelerated waves spawn with less cooldown; tower level-up costs keep scaling at level 5 and above; Earned Mastery 0.5% → 0.25% per level; Endless leaderboards reset — [Steam news v1.1.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1826362059932801)
- **[DEV]** 13 Mar 2026, v1.1.5: Unrestricted Endless for Levels 1–8; Level 2 Endless limit 1,000 → 2,500 triangles; health scaling of Endless waves above 20 increased again; duplicate-artifact counting fixed in token-limited modes; Level 9 leaderboard reset — [Steam news v1.1.5](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1826992588595488)
- **[DEV]** 27 Mar 2026, v1.1.6: Level 2 Endless waves updated "to reduce sudden spikes in difficulty"; pathing rewritten so enemies split more evenly across multi-path maps — [Steam news v1.1.6](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1828441623104647)
- **[DEV]** 1 Apr 2026, v1.1.7: one fix for tower slots disappearing when building — [Steam news v1.1.7](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1828894815553850)
- **[DEV]** 13 Apr 2026, v1.1.8, the last patch found: Token Limit no longer awards stars by mistake; the Artifact Level star requirement is enforced — [Steam news v1.1.8](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1829528821314809)
- **[DATA 1.0.6]** Cross-check of the data against these notes. Matches: Earned Mastery 0.5% per level; Disintegration Station 15 ticks; Light Arrows −5% per level; Dancing Arrows +20% / −10% for an hourglass; Reactor Surge 2 × 0.15 s; burn stacking 10% with 3 levels of Stacked Heat; burn soft cap at 1,000; frostfire slow 15%; Level 8 goal 175,000; Big Game Hunter +10% crit; Level 3 goal 50,000 and Level 2 coin-cannon rule (both pre-v1.1.3). Mismatches: Multi-Combust 3 ticks and Arc Flash 50 ticks (section 3) — [web demo pack v1.0.6: gameplay/upgrade_tree/upgrades.gd, gameplay/level/levels.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)

### Inferences

- The developer balanced by lowering the bar and widening the path, not by cutting the top build. Of the launch-window changes only two are nerfs (frostfire slow, burn stacking ratio) and both corrected side effects of the developer's own buff one day earlier.
- The two root causes named in v1.0.4 are general lessons. First, a finite tree plus a hard wall produces dead ends, so some sinks must stay open (higher caps on basic damage upgrades). Second, upgrades with hidden downsides are read as traps by an incremental audience, so trade-off upgrades need to be clearly signposted or made additive.
- Difficulty of specific levels was tuned at least five times (Levels 2 and 3 in the demo, 5 and 6 in v1.0.2, 7 and 8 in v1.0.4, the endgame as a whole), always downward after launch. The telemetry added in v0.1.0 and the damage breakdown added in v0.9.4 are the tools that made this possible.
- Endless exposed three uncapped loops in one day: free tower levels through Earned Mastery and flat costs, unlimited early-wave stacking, and health scaling that was too slow. Each fix added a cap or a steeper curve rather than a new mechanic.

### Gaps

- Exact numbers for "reduced the difficulty across the board" (v1.0.2), the Level 5–6 changes and the Level 7 boss change: not published.
- Unlisted changes between v0.2.2 and v0.9.4 ("all the tweaks … over the past two months"): not published.
- Balance changes on mobile-only builds, if any: not found; the App Store version history lists the same versions — [App Store page](https://apps.apple.com/us/app/outhold/id6758839020)
- Steam reviews (API returned a redirect), Reddit and the developer's Discord were not accessible, so balance discussion there is not covered.

## 9. Dominance: what is considered overpowered, mandatory or useless, what forces build changes, and how the developer responded

### Takeaway

At launch the strongest play was stacking Burn behind a single fire-enchanted, pulse-charged Arrow Tower, and several upgrades were traps that players had to un-buy; the developer fixed the traps in v1.0.4 instead of nerfing the build. Since then the community's consistent favourite is the Arrow Tower (the only single-target tower, with the largest branch and both answers to Shielders) backed by Bank Towers and Pulse Towers. The mechanics that actually force a different build are the per-level Build Specialization goals, Token Limits, Shielders and pre-enchanted slots — not enemy resistances, which the game does not have.

### Cited Findings

- **[PLAYER]** Launch week, Prestige: "REMOVE arc-flash and multi-combust from active tech … It cripples and basically denies any damage scaling vs bosses" — [Steam forum, 16 Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/792200849038398271/)
- **[PLAYER]** Launch week: "fire towers deal the most damage in game by far due to burn scaling by 25% every attack"; combust upgrades make them "almost useless" — [Steam forum, 16 Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/792200849038412238/)
- **[PLAYER]** Launch week: "Fire lightning + Pulse for all the mobs, then Fire arrow for boss"; with it one player "one-shotted each of levels 5-9" — [Steam forum, 16 Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/792200849038398271/)
- **[PLAYER]** Launch-week Prestige guide: put all coins into one fire-enchanted Arrow Tower (levels 8–10) charged by Pulse Towers; "this fire arrow thing IS the hidden meta of this game"; "maxing everything out is a bad decision"; "the post-endgame forcing me to just one option to progress" — [Steam guide "prestige levels 6 to 9", 14–18 Dec 2025](https://steamcommunity.com/sharedfiles/filedetails/?id=3624209724)
- **[PLAYER]** Trap upgrades at launch: the Arrow fire-rate-for-damage nodes are "a direct nerf and should be avoid most of the time" — [Steam forum, 16 Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/792200849038398271/)
- **[DEV]** Response to the above: v1.0.4 made Combust additive, made burn stack by default, softened Light Arrows and Dancing Arrows, and stated the aim of removing "anti-synergies" — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **[PLAYER]** After v1.0.4 the same guide notes the combust upgrades "dont have downsides as of 1.0.4", and a commenter on 22 Dec 2025: "The levels are easier now. I could not do Level 6 before but now I passed without trying." — [Steam guide "prestige levels 6 to 9"](https://steamcommunity.com/sharedfiles/filedetails/?id=3624209724)
- **[PLAYER]** Arrow Tower as favourite (20 Dec 2025): "after barely 3 hours I beat the main game almost only using & minmaxing the Arrow tower"; it has "a disproportionately high amount of upgrades (both in quantity and in synergies)"; Prestige was beaten "mostly spamming Arrow towers but this time with support from Pulses and Banks" — [Steam forum](https://steamcommunity.com/app/3767740/discussions/0/695374081774610942/)
- **[PLAYER]** Same thread: "arrow towers plus banks" carried the last stages; "for single target there's no competition really" — [Steam forum, Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/695374081774610942/)
- **[PLAYER]** April 2026: "I completed most of the game just using arrow towers. Maxed them out and the exploding grunts/elites. I think there were only 2 levels where I had to use a fire tower or a lightning tower to claim the special build rewards." — [Steam forum, 7 Apr 2026](https://steamcommunity.com/app/3767740/discussions/0/804596134287804259/)
- **[PLAYER]** One build clears every Prestige level with Auto Level on: "Place down all towers … Enable auto-level towers … start 1 wave at a time" — [Steam guide "Prestige - All levels, one build", 3 Jan 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3638228972)
- **[PLAYER]** Bank Towers as mandatory on Level 10: "Getting Bank Towers on each lane is a pretty much must" — [Steam forum, 16 Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/792200849038412238/)
- **[PLAYER]** Bank Towers in Endless: "bank supremacy"; "banks make it so easy to get the upgrades necessary to hold off later waves" — [Steam guide "Endless Guide", 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3727495873)
- **[PLAYER]** Demo: "the coin cannon + bank + golden arrows was kinda busted" — [Steam forum, 2026](https://steamcommunity.com/app/3767740/discussions/0/805719526076343654/)
- **[DEV]** Bank Towers are the one tower the developer made more expensive before release (v1.0.0) — [Steam news v1.0.0](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592120275)
- **[PLAYER]** Demo comments, autumn 2025: "damage link (pulse) is sooo op to deal with hordes of enemies"; "Multihit is overpriced and underpowered"; "fire tower needs a buff" — [itch.io comments](https://tellusgames.itch.io/outhold/comments)
- **[PLAYER]** Lightning with the Earth artifact "will near solo carry two lanes"; "earth artifact electric tower, cooks just about everything" (Level 10) — [Steam forum, 16 Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/792200849038412238/)
- **[DEV]** Useless by the developer's own account: Big Game Hunter, whose "utility was questionable at best" (reworked in v1.0.2) — [Steam news v1.0.2](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1818752592133879)
- **[DEV]** Removed outright: "Combustion Power" (increased damage on Combust explosions), in v1.0.4 — [Steam news v1.0.4](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1819386365090158)
- **[DEV]** The developer asked stuck players for their builds "to see what we could do on our end to buff the builds that are having a harder time" — [Steam forum, developer reply, Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/695373728984345459/)
- **[PLAYER]** Complaint about the Prestige and Token challenges: "I'm not a fan of puzzle games, I thought this was an incremental game" — [Steam forum, 14 Dec 2025](https://steamcommunity.com/app/3767740/discussions/0/792200849038315985/)
- **[PLAYER]** Complaint about the demo: "Instead of strategy, it's iteration, just keep changing upgrades until win" — [Steam forum, Sep 2025](https://steamcommunity.com/app/3767740/discussions/0/599662719723985236/)
- **[PLAYER]** Review digest: "Each of the 10 levels needs a tailored build strategy"; the most common negatives are the lack of a speed-up and the short length — [Vaporlens review summary](https://vaporlens.app/app/3767740/outhold.md)
- **[PLAYER]** Endless before v1.1.4: "wave 196 … one tower killing everyting @ level 4650 and 100% damage done", later "level 6549 after wave 254" — [Steam forum, 9 Mar 2026](https://steamcommunity.com/app/3767740/discussions/0/809096929241936558/)
- **[DEV]** The developer answered that thread the next day with the v1.1.4 Endless balance patch — [Steam forum, developer reply, 10 Mar 2026](https://steamcommunity.com/app/3767740/discussions/0/809096929241936558/)
- **[PLAYER]** After v1.1.4 an Endless Level 9 run ended at wave 55 with a top tower of level 22, and the damage chart was led by Poison (48%) and the Bank Tower (24%) — [Steam guide "Endless Guide", 2026](https://steamcommunity.com/sharedfiles/filedetails/?id=3727495873)
- **[DATA 1.0.6]** Mechanics that force a build change: nine different Build Specialization tasks (section 7); Token Limits that cap spent tokens and artifacts; Shielders, whose aura nullifies everything except Arrow "Piercing Shot" and Poison with "Corrosion"; Leapers that skip parts of the path; Level 10 with 46 bosses in one stream; pre-enchanted slots — [web demo pack v1.0.6: gameplay/level/levels.gd, gameplay/status_effects/shielded_status.gd](https://html-classic.itch.zone/html/13820450-1489126/index.pck)
- **[DEV]** v1.1.3 changed the Level 2 build challenge to forbid only Arrow Tower damage — the one goal that now names the favourite tower — [Steam news v1.1.3](https://steamstore-a.akamaihd.net/news/externalpost/steam_community_announcements/1826362059929818)

### Inferences

- Outhold never solved the favourite problem; it made the favourite optional. The Arrow Tower stayed the easiest way through the campaign for ten months of player reports, and no patch reduced it. The game still feels varied because goals pay scarce currency for using other archetypes, not because other towers are needed to win.
- The Arrow Tower's dominance has structural causes that a designer can check for in advance: it is the only single-target tower in a game whose hard checks are bosses; its branch is the largest (35 nodes) and holds the general damage multipliers (crit, multicrit, Vulnerable); it owns both counters to the only immunity mechanic; and most cross-status triggers need direct hits. Any one of these alone would be harmless.
- For a game that wants "no obvious favourites" through unit traits and damage-type resistances, the Shielder is the closest reference and also a warning. A counter-mechanic only spreads usage if the answer to it lives in a different branch from the current best build. Otherwise it reinforces the favourite.
- Economy towers become mandatory whenever their return is unconditional. Players call Banks a must on every lane; the developer's only levers were price (v1.0.0) and, in Endless, cost scaling. A cap per level, diminishing returns per extra Bank beyond price, or a risk (the Bank's cell could be a weak point for enemies that fight back) would be stronger levers.
- The launch "puzzle" complaints came from the endgame asking for one narrow build after a campaign that allowed anything. The developer's fix order is instructive: first lower the numbers (v1.0.2), then remove the traps (v1.0.4), then add content that gives more power (more slots, pre-enchanted slots, later a second copy of each artifact). Each step widened the set of winning builds.
- Free respec changes what "overpowered" means. Because any build can be swapped in for free, one dominant build per level is enough for the whole player base to converge on it within days (guides appeared two days after launch). Balance therefore has to hold per level, not on average across the tree.

### Gaps

- Usage statistics by tower or upgrade: the developer collects telemetry but has published none.
- Community tier lists after April 2026: not found. Steam reviews, Reddit and Discord were not accessible.
- Builds shared as imgur albums in the threads were not fetched.
- No developer statement was found on whether the Arrow Tower is considered too strong.
