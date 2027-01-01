using Code.Game.Features.Town;
using Code.Game.StaticData.Research;

namespace Code.Game.StaticData.Configs
{
    public static class ResearchCatalogDefaults
    {
        public static ResearchBranchDefinition[] CreateBranches() => new ResearchBranchDefinition[]
        {
            Branch("Units", ResearchLinkDirection.West,
                Node(ResearchId.Pawns, "Pawn", "Unlocks the knife pawn. Requires Houses.", 5, new UnitSlotUnlockResearchEffect { Kind = UnitKind.Pawn }, true, BuildingType.Houses, 1, kind: ResearchNodeKind.Special),
                Branch("Knights", ResearchLinkDirection.West,
                    Node(ResearchId.Knights, "Knights", "Unlocks the basic knight. Requires Barracks.", 0, new UnitSlotUnlockResearchEffect { Kind = UnitKind.Knight }, true, BuildingType.Barracks, 1, kind: ResearchNodeKind.Special),
                    Branch("Block", ResearchLinkDirection.SouthWest,
                        Node(ResearchId.Block1, "Block", "Each level gives knights and paladins 10% block chance.", 15, new KnightBlockResearchEffect { Value = 0.1f }, kind: ResearchNodeKind.Defense, nextLevels: Costs(30, 45, 60, 80))),
                    Node(ResearchId.VeteranKnight, "Veteran", "Unlocks a stronger knight. Requires Barracks.", 50, new KnightUnlockResearchEffect { Priority = 1 }, true, BuildingType.Barracks, 1, kind: ResearchNodeKind.Special),
                    Node(ResearchId.Paladin, "Paladin", "Unlocks the paladin: a tough defender with a shield and a war hammer. Requires Church.", 80, new UnitSlotUnlockResearchEffect { Kind = UnitKind.Paladin }, true, BuildingType.Church, 1, kind: ResearchNodeKind.Special),
                    Branch("Hammer Stun", ResearchLinkDirection.SouthWest,
                        Node(ResearchId.PaladinStun, "Hammer Stun", "Each level gives a paladin's blow a 5% chance to stun the enemy for 0.5 seconds.", 10, new PaladinStunResearchEffect { Value = 0.05f }, kind: ResearchNodeKind.Attack, nextLevels: Costs(10, 15, 15, 20, 25, 30, 30, 35, 40)))),
                Branch("Archers", ResearchLinkDirection.NorthWest,
                    Node(ResearchId.Archers, "Archers", "Unlocks archers. Requires Archery.", 10, new UnitSlotUnlockResearchEffect { Kind = UnitKind.Archer }, true, BuildingType.Archery, 1, kind: ResearchNodeKind.Special),
                    // The upgrade configs of the monk nodes are assigned in the catalog asset.
                    Branch("Monks", ResearchLinkDirection.West,
                        Node(ResearchId.Monks, "Monks", "Unlocks monks, who heal wounded defenders. Requires Archery.", 15, new UnitSlotUnlockResearchEffect { Kind = UnitKind.Monk }, true, BuildingType.Archery, 1, kind: ResearchNodeKind.Special),
                        Node(ResearchId.MonkSelfHeal, "Self Heal", "Monks can heal themselves.", 30, new UnitUpgradeResearchEffect { Kind = UnitKind.Monk }, kind: ResearchNodeKind.Defense),
                        Node(ResearchId.MonkSmite, "Smite", "Monks attack enemies when nobody needs healing.", 60, new UnitUpgradeResearchEffect { Kind = UnitKind.Monk }, kind: ResearchNodeKind.Attack))),
                Branch("Defense", ResearchLinkDirection.SouthWest,
                    Node(ResearchId.Defense1, "Defense", "Defenders gain 4 resistance per level.", 10, new ResistanceResearchEffect { Value = 4 }, kind: ResearchNodeKind.Defense, nextLevels: Costs(20, 40, 80, 160)))),

            Branch("Gold", ResearchLinkDirection.SouthWest,
                Node(ResearchId.Gold1, "Gold", "Gold income +20% per level.", 10, new GoldIncomeResearchEffect { Value = 0.2f }, nextLevels: Costs(20, 40, 80, 160))),

            // The mirror of the archer tower on the other side of the road to the magic.
            new ResearchBranchDefinition("Light Tower", ResearchLinkDirection.NorthWest, new ResearchBranchEntry[]
            {
                Node(ResearchId.LightTower, "Light Tower", "Opens light tower research. Requires Light Tower.", 15, null, true, BuildingType.LightTower, 1, kind: ResearchNodeKind.Special),
                Bonuses("Light Tower", ResearchLinkDirection.NorthWest, TowerKind.Light, ResearchId.LightDamage),
                Branch("Light Tower II", ResearchLinkDirection.North,
                    Node(ResearchId.LightTower2, "Radiant Eye", "Light towers can be upgraded to level 2: a stronger ray that blinds for longer. Requires the second level of the Light Tower.", 45, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.LightTower, 2, kind: ResearchNodeKind.Special),
                    Node(ResearchId.LightTower3, "Seraph Eye", "Light towers can be upgraded to level 3: a wide ray that blinds everyone it goes through for two seconds. Requires the third level of the Light Tower.", 65, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.LightTower, 3, kind: ResearchNodeKind.Special))
            }),

            Branch("Bonus Pig", ResearchLinkDirection.South,
                Node(ResearchId.BonusPig1, "Bonus Pig", "Each level adds a 10% chance of an extra pig in each wave.", 10, new BonusPigResearchEffect { Value = 0.1f }, nextLevels: Costs(20, 40, 80, 160))),

            // The mage tower is the church's second level. It sits five steps out, past the levels of the light and archer towers, so its five elements can fan around it;
            // the skills of an element go on along the element's own branch.
            new ResearchBranchDefinition("Magic", ResearchLinkDirection.North, new ResearchBranchEntry[]
            {
                Node(ResearchId.MageTower, "Mage Tower", "Opens magic research. Requires the Mage Tower, the second level of the Church.", 20, null, true, BuildingType.Church, 2, kind: ResearchNodeKind.Special),
                Branch("Chaos Magic", ResearchLinkDirection.West,
                    Node(ResearchId.MagicDark, "Chaos Magic", "Opens chaos magic research.", 15, kind: ResearchNodeKind.Special),
                    Node(ResearchId.Polymorph1, "Polymorph I", "Unlocks the Polymorph spell: it turns one enemy into a harmless pig for 8 seconds. Does not work on bosses. Equip it in a magic slot.", 25, new AbilityUnlockResearchEffect { Kind = AbilityKind.Polymorph }, kind: ResearchNodeKind.Attack)),
                Branch("Lightning Magic", ResearchLinkDirection.NorthEast,
                    Node(ResearchId.MagicLightning, "Lightning Magic", "Opens lightning magic research.", 15, kind: ResearchNodeKind.Special),
                    Node(ResearchId.LightningStrike1, "Lightning Strike I", "Unlocks the Lightning Strike spell: it hits one enemy. Equip it in a magic slot.", 25, new AbilityUnlockResearchEffect { Kind = AbilityKind.Lightning }, kind: ResearchNodeKind.Attack),
                    Node(ResearchId.ChainLightning1, "Chain Lightning I", "Unlocks the Chain Lightning spell: it hits an enemy and jumps on to up to three more nearby, weaker each time. Equip it in a magic slot. Requires the Mage Tower II, the third level of the Church.", 40, new AbilityUnlockResearchEffect { Kind = AbilityKind.ChainLightning }, true, BuildingType.Church, 3, kind: ResearchNodeKind.Attack)),
                Branch("Ice Magic", ResearchLinkDirection.NorthWest,
                    Node(ResearchId.MagicIce, "Ice Magic", "Opens ice magic research.", 15, kind: ResearchNodeKind.Special),
                    Node(ResearchId.IceFreeze1, "Freeze I", "Unlocks the Freeze spell. Equip it in a magic slot.", 25, new AbilityUnlockResearchEffect { Kind = AbilityKind.Freeze }, kind: ResearchNodeKind.Attack),
                    Node(ResearchId.IceWall1, "Ice Wall I", "Unlocks the Ice Wall spell: a line of ice crystals blocks the way. Each one breaks after two hits, the rest melt in 15 seconds. Equip it in a magic slot. Requires the Mage Tower II, the third level of the Church.", 40, new AbilityUnlockResearchEffect { Kind = AbilityKind.IceWall }, true, BuildingType.Church, 3, kind: ResearchNodeKind.Defense)),
                Branch("Light Magic", ResearchLinkDirection.North,
                    Node(ResearchId.MagicLight, "Light Magic", "Opens light magic research.", 15, kind: ResearchNodeKind.Special)),
                Branch("Fire Magic", ResearchLinkDirection.East,
                    Node(ResearchId.MagicFire, "Fire Magic", "Opens fire magic research.", 15, kind: ResearchNodeKind.Special),
                    Branch("Fire", ResearchLinkDirection.NorthEast,
                        Node(ResearchId.Fire1, "Fire", "Fire damage +1 per level.", 10, new FireDamageResearchEffect { Value = 1 }, kind: ResearchNodeKind.Attack, nextLevels: Costs(20, 40, 80, 160))),
                    Node(ResearchId.Meteor1, "Meteor I", "Unlocks Meteor: it falls after a moment, hits every enemy in the area and sets them on fire.", 25, new AbilityUnlockResearchEffect { Kind = AbilityKind.Meteor }, kind: ResearchNodeKind.Attack),
                    Node(ResearchId.Ignite1, "Ignite I", "Unlocks Ignite: burning enemies in the area take the whole burn at once, tripled. Requires the Mage Tower II.", 40, new AbilityUnlockResearchEffect { Kind = AbilityKind.Ignite }, true, BuildingType.Church, 3, kind: ResearchNodeKind.Attack)),
                Branch("Mana", ResearchLinkDirection.WestNorthWest,
                    Node(ResearchId.ManaFlow1, "Mana Flow", "Brings 1 mana per level every 3 seconds of a wave. Levels 2 and 3 require the Mage Tower II.", 25, new ManaIncomeResearchEffect { Value = 1 }, nextLevels: new ResearchLevelDefinition[] { new(40, BuildingType.Church, 3), new(60, BuildingType.Church, 3) }))
            }, 5),

            // One branch per tower: its root needs the town building, then come its upgrades and,
            // down the middle, the bonuses for that tower kind only.
            // The upgrade configs of the tower nodes are assigned in the catalog asset.
            TowerBranch("Archer Tower", ResearchLinkDirection.NorthEast, TowerKind.Archer,
                Node(ResearchId.ArcherTower, "Archer Tower", "Opens archer tower research. Requires Archer Tower.", 5, null, true, BuildingType.ArcherTower, 1, kind: ResearchNodeKind.Special),
                ResearchId.ArcherDamage,
                Branch("Archer Tower II", ResearchLinkDirection.North,
                    Node(ResearchId.ArcherTower2, "Archer Tower II", "Archer towers can be upgraded to level 2: they shoot two arrows at two different enemies. Requires the second level of the Archer Tower.", 30, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.ArcherTower, 2, kind: ResearchNodeKind.Special),
                    Branch("Micro Stun", ResearchLinkDirection.NorthEast,
                        Node(ResearchId.MicroStun1, "Micro Stun", "Arrows of level 2 and 3 archer towers get +5% stun chance per level, for 0.5 seconds.", 10, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack, nextLevels: Costs(10, 15, 15, 20, 25, 25, 30, 35, 40, 45, 50, 55, 60, 65))),
                    Node(ResearchId.ArcherTower3, "Archer Tower III", "Archer towers can be upgraded to level 3: volleys of three stronger arrows at three different enemies. Requires the third level of the Archer Tower.", 55, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.ArcherTower, 3, kind: ResearchNodeKind.Special))),

            TowerBranch("Ice Tower", ResearchLinkDirection.East, TowerKind.Ice,
                Node(ResearchId.IceTower, "Ice Tower", "Opens ice tower research. Requires Ice Tower.", 10, null, true, BuildingType.IceTower, 1, kind: ResearchNodeKind.Special),
                ResearchId.IceDamage,
                Branch("Ice Tower II", ResearchLinkDirection.NorthEast,
                    Node(ResearchId.IceTower2, "Ice Tower II", "Ice towers can be upgraded to level 2: more damage and a longer reach. Requires the second level of the Ice Tower.", 40, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.IceTower, 2, kind: ResearchNodeKind.Special),
                    Branch("Ice Area", ResearchLinkDirection.East,
                        Node(ResearchId.IceArea1, "Area Radius", "Ice towers of every level freeze a 15% wider area per level.", 50, Stat(TowerKind.Ice, TowerStat.AreaRadius, 0.15f), kind: ResearchNodeKind.Attack, nextLevels: Costs(70, 90))),
                    Node(ResearchId.IceTower3, "Ice Tower III", "Ice towers can be upgraded to level 3: a freezing beam that strongly slows the target and every enemy around it. Requires the third level of the Ice Tower.", 60, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.IceTower, 3, kind: ResearchNodeKind.Special))),

            // The fire tower grows in a line, each level needs the same level of the town building;
            // every level has its own bonus chain to the side.
            new ResearchBranchDefinition("Fire Tower", ResearchLinkDirection.SouthEast, new ResearchBranchEntry[]
            {
                Node(ResearchId.FireTower, "Fire Tower", "Opens fire tower research. Requires Fire Tower.", 10, null, true, BuildingType.FireTower, 1, kind: ResearchNodeKind.Special),
                Bonuses("Fire Tower", ResearchLinkDirection.East, TowerKind.Fire, ResearchId.FireTowerDamage),
                Node(ResearchId.FireTower2, "Combustion Tower", "Fire towers can be upgraded to level 2 and set enemies on fire. Requires the Combustion Tower, the second level of the Fire Tower.", 40, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.FireTower, 2, kind: ResearchNodeKind.Special),
                Branch("Burn", ResearchLinkDirection.East,
                    Node(ResearchId.FireBurnDamage1, "Burn Damage", "Burns set by fire towers deal 25% more damage per level.", 30, Stat(TowerKind.Fire, TowerStat.BurnDamage, 0.25f), kind: ResearchNodeKind.Attack, nextLevels: Costs(45)),
                    Node(ResearchId.FireBurnDuration1, "Burn Duration", "Burns set by fire towers last 34% longer per level.", 55, Stat(TowerKind.Fire, TowerStat.BurnDuration, 0.34f), kind: ResearchNodeKind.Attack, nextLevels: Costs(70))),
                Node(ResearchId.FireTower3, "Inferno Tower", "Fire towers can be upgraded to level 3: their fireballs explode and set every enemy around on fire. Requires the Inferno Tower, the third level of the Fire Tower.", 60, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.FireTower, 3, kind: ResearchNodeKind.Special),
                Branch("Area", ResearchLinkDirection.East,
                    Node(ResearchId.FireArea1, "Area Radius", "Fire tower explosions are 15% wider per level.", 50, Stat(TowerKind.Fire, TowerStat.AreaRadius, 0.15f), kind: ResearchNodeKind.Attack, nextLevels: Costs(70, 90)))
            }),

            ChaosTowerBranch(),
            LightningTowerBranch()
        };

        // Its root sits between the defense and the fire tower branches (the eight main directions from the center are taken);
        // then a line of levels, each needs the same level of the town building.
        private static ResearchBranchDefinition ChaosTowerBranch() =>
            new("Chaos Tower", ResearchLinkDirection.SouthSouthEast, new ResearchBranchEntry[]
            {
                Node(ResearchId.ChaosTower, "Chaos Tower", "Opens chaos tower research. Requires Chaos Tower.", 15, null, true, BuildingType.ChaosTower, 1, kind: ResearchNodeKind.Special),
                Bonuses("Chaos Tower", ResearchLinkDirection.SouthEast, TowerKind.Chaos, ResearchId.ChaosDamage),
                Branch("Chaos Tower II", ResearchLinkDirection.South,
                    Node(ResearchId.ChaosTower2, "Burning Skull", "Chaos towers can be upgraded to level 2: a stronger beam that reaches farther. Requires the second level of the Chaos Tower.", 45, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.ChaosTower, 2, kind: ResearchNodeKind.Special),
                    Node(ResearchId.ChaosTower3, "Horned Skull", "Chaos towers can be upgraded to level 3: the beam grows up to three times stronger while it burns one enemy. Requires the third level of the Chaos Tower.", 65, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.ChaosTower, 3, kind: ResearchNodeKind.Special))
            });

        // The mirror of the chaos tower on the other side of the defense branch.
        private static ResearchBranchDefinition LightningTowerBranch() =>
            new("Storm Tower", ResearchLinkDirection.SouthSouthWest, new ResearchBranchEntry[]
            {
                Node(ResearchId.LightningTower, "Storm Tower", "Opens storm tower research. Requires Storm Tower.", 15, null, true, BuildingType.LightningTower, 1, kind: ResearchNodeKind.Special),
                Bonuses("Storm Tower", ResearchLinkDirection.SouthWest, TowerKind.Lightning, ResearchId.LightningDamage),
                Branch("Storm Tower II", ResearchLinkDirection.South,
                    Node(ResearchId.LightningTower2, "Thundercloud", "Storm towers can be upgraded to level 2: the lightning jumps to four enemies, and shocked enemies take 20% more damage. Requires the second level of the Storm Tower.", 45, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.LightningTower, 2, kind: ResearchNodeKind.Special),
                    Node(ResearchId.LightningTower3, "Tempest", "Storm towers can be upgraded to level 3: the lightning jumps to six enemies, and shocked enemies take 25% more damage. Requires the third level of the Storm Tower.", 65, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.LightningTower, 3, kind: ResearchNodeKind.Special))
            });

        // root, then the upgrade branches, then the bonus chain of the kind (Damage, Speed, Range, Discount ids in a row) along the branch direction.
        private static ResearchBranchDefinition TowerBranch(
            string name,
            ResearchLinkDirection direction,
            TowerKind kind,
            ResearchNodeDefinition root,
            ResearchId firstBonus,
            params ResearchBranchDefinition[] upgrades)
        {
            var entries = new ResearchBranchEntry[upgrades.Length + 2];
            entries[0] = root;

            for (var i = 0; i < upgrades.Length; i++)
                entries[i + 1] = upgrades[i];

            entries[^1] = Bonuses(name, direction, kind, firstBonus);

            return new ResearchBranchDefinition(name, direction, entries);
        }

        // The bonus chain of a tower kind: Damage, Speed, Range, Discount ids in a row.
        private static ResearchBranchDefinition Bonuses(string name, ResearchLinkDirection direction, TowerKind kind, ResearchId firstBonus)
        {
            var title = name.Replace(" Tower", string.Empty);

            return Branch(name + " Bonuses", direction,
                Node(firstBonus, title + " Damage", "These towers deal 10% more damage.", 15, Stat(kind, TowerStat.Damage, 0.1f), kind: ResearchNodeKind.Attack),
                Node(firstBonus + 1, title + " Speed", "These towers attack 10% faster.", 20, Stat(kind, TowerStat.AttackSpeed, 0.1f), kind: ResearchNodeKind.Attack),
                Node(firstBonus + 2, title + " Range", "These towers reach 10% farther.", 25, Stat(kind, TowerStat.Range, 0.1f)),
                Node(firstBonus + 3, title + " Cost", "These towers and their upgrades cost 10% less gold.", 30, Stat(kind, TowerStat.Discount, 0.1f)));
        }

        // Prices of the levels from the second one.
        private static ResearchLevelDefinition[] Costs(params int[] costs)
        {
            var levels = new ResearchLevelDefinition[costs.Length];

            for (var i = 0; i < costs.Length; i++)
                levels[i] = new ResearchLevelDefinition(costs[i]);

            return levels;
        }

        private static TowerStatResearchEffect Stat(TowerKind kind, TowerStat stat, float value) => new() { Kind = kind, Stat = stat, Value = value };

        private static ResearchBranchDefinition Branch(string name, ResearchLinkDirection direction, params ResearchBranchEntry[] entries) =>
            new(name, direction, entries);

        private static ResearchNodeDefinition Node(
            ResearchId id,
            string title,
            string description,
            int cost,
            ResearchEffect effect = null,
            bool barracks = false,
            BuildingType building = BuildingType.Barracks,
            int buildingLevel = 1,
            int startingLevel = 0,
            ResearchNodeKind kind = ResearchNodeKind.Normal,
            ResearchLevelDefinition[] nextLevels = null) =>
            new(
                id,
                title,
                description,
                cost,
                effect,
                startingLevel,
                barracks,
                building,
                buildingLevel,
                kind,
                nextLevels);
    }
}
