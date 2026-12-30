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
                        Node(ResearchId.Block1, "Block I", "Knights gain 10% block chance.", 15, new KnightBlockResearchEffect { Value = 0.1f }, kind: ResearchNodeKind.Defense),
                        Node(ResearchId.Block2, "Block II", "Knights gain 10% block chance.", 30, new KnightBlockResearchEffect { Value = 0.1f }, kind: ResearchNodeKind.Defense),
                        Node(ResearchId.Block3, "Block III", "Knights gain 10% block chance.", 45, new KnightBlockResearchEffect { Value = 0.1f }, kind: ResearchNodeKind.Defense),
                        Node(ResearchId.Block4, "Block IV", "Knights gain 10% block chance.", 60, new KnightBlockResearchEffect { Value = 0.1f }, kind: ResearchNodeKind.Defense),
                        Node(ResearchId.Block5, "Block V", "Knights gain 10% block chance.", 80, new KnightBlockResearchEffect { Value = 0.1f }, kind: ResearchNodeKind.Defense)),
                    Node(ResearchId.VeteranKnight, "Veteran", "Unlocks a stronger knight. Requires Barracks.", 50, new KnightUnlockResearchEffect { Priority = 1 }, true, BuildingType.Barracks, 1, kind: ResearchNodeKind.Special),
                    Node(ResearchId.EliteKnight, "Elite", "Unlocks the strongest knight.", 150, new KnightUnlockResearchEffect { Priority = 2 }, kind: ResearchNodeKind.Special)),
                Branch("Archers", ResearchLinkDirection.NorthWest,
                    Node(ResearchId.Archers, "Archers", "Unlocks archers. Requires Archery.", 10, new UnitSlotUnlockResearchEffect { Kind = UnitKind.Archer }, true, BuildingType.Archery, 1, kind: ResearchNodeKind.Special),
                    // The upgrade configs of the monk nodes are assigned in the catalog asset.
                    Branch("Monks", ResearchLinkDirection.West,
                        Node(ResearchId.Monks, "Monks", "Unlocks monks, who heal wounded defenders. Requires Archery.", 15, new UnitSlotUnlockResearchEffect { Kind = UnitKind.Monk }, true, BuildingType.Archery, 1, kind: ResearchNodeKind.Special),
                        Node(ResearchId.MonkSelfHeal, "Self Heal", "Monks can heal themselves.", 30, new UnitUpgradeResearchEffect { Kind = UnitKind.Monk }, kind: ResearchNodeKind.Defense),
                        Node(ResearchId.MonkSmite, "Smite", "Monks attack enemies when nobody needs healing.", 60, new UnitUpgradeResearchEffect { Kind = UnitKind.Monk }, kind: ResearchNodeKind.Attack)))),

            Branch("Gold", ResearchLinkDirection.SouthWest,
                Node(ResearchId.Gold1, "Gold I", "Gold income +20%.", 10, new GoldIncomeResearchEffect { Value = 0.2f }),
                Branch("Bonus Pig", ResearchLinkDirection.West,
                    Node(ResearchId.BonusPig1, "Bonus Pig I", "Each wave has a 10% chance to bring an extra pig.", 10, new BonusPigResearchEffect { Value = 0.1f }),
                    Branch("Bonus Pig II", ResearchLinkDirection.SouthWest,
                        Node(ResearchId.BonusPig2, "Bonus Pig II", "The chance of an extra pig in each wave grows by 10%.", 20, new BonusPigResearchEffect { Value = 0.1f }),
                        Node(ResearchId.BonusPig3, "Bonus Pig III", "The chance of an extra pig in each wave grows by 10%.", 40, new BonusPigResearchEffect { Value = 0.1f }),
                        Node(ResearchId.BonusPig4, "Bonus Pig IV", "The chance of an extra pig in each wave grows by 10%.", 80, new BonusPigResearchEffect { Value = 0.1f }),
                        Node(ResearchId.BonusPig5, "Bonus Pig V", "The chance of an extra pig in each wave grows by 10%.", 160, new BonusPigResearchEffect { Value = 0.1f }))),
                Node(ResearchId.Gold2, "Gold II", "Gold income +20%.", 20, new GoldIncomeResearchEffect { Value = 0.2f }),
                Node(ResearchId.Gold3, "Gold III", "Gold income +20%.", 40, new GoldIncomeResearchEffect { Value = 0.2f }),
                Node(ResearchId.Gold4, "Gold IV", "Gold income +20%.", 80, new GoldIncomeResearchEffect { Value = 0.2f }),
                Node(ResearchId.Gold5, "Gold V", "Gold income +20%.", 160, new GoldIncomeResearchEffect { Value = 0.2f })),

            // Its root sits three steps out: closer ones are beside the levels of the archer tower.
            new ResearchBranchDefinition("Light Tower", ResearchLinkDirection.North, new ResearchBranchEntry[]
            {
                Node(ResearchId.LightTower, "Light Tower", "Opens light tower research. Requires Light Tower.", 15, null, true, BuildingType.LightTower, 1, kind: ResearchNodeKind.Special),
                Bonuses("Light Tower", ResearchLinkDirection.NorthEast, TowerKind.Light, ResearchId.LightDamage),
                Node(ResearchId.LightTower2, "Radiant Eye", "Light towers can be upgraded to level 2: a stronger ray that blinds for longer. Requires the second level of the Light Tower.", 45, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.LightTower, 2, kind: ResearchNodeKind.Special),
                Node(ResearchId.LightTower3, "Seraph Eye", "Light towers can be upgraded to level 3: a wide ray that blinds everyone it goes through for two seconds. Requires the third level of the Light Tower.", 65, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.LightTower, 3, kind: ResearchNodeKind.Special)
            }, 3),

            Branch("Defense", ResearchLinkDirection.South,
                Node(ResearchId.Defense1, "Defense I", "Defenders gain 4 resistance.", 10, new ResistanceResearchEffect { Value = 4 }, kind: ResearchNodeKind.Defense),
                Node(ResearchId.Defense2, "Defense II", "Defenders gain 4 resistance.", 20, new ResistanceResearchEffect { Value = 4 }, kind: ResearchNodeKind.Defense),
                Node(ResearchId.Defense3, "Defense III", "Defenders gain 4 resistance.", 40, new ResistanceResearchEffect { Value = 4 }, kind: ResearchNodeKind.Defense),
                Node(ResearchId.Defense4, "Defense IV", "Defenders gain 4 resistance.", 80, new ResistanceResearchEffect { Value = 4 }, kind: ResearchNodeKind.Defense),
                Node(ResearchId.Defense5, "Defense V", "Defenders gain 4 resistance.", 160, new ResistanceResearchEffect { Value = 4 }, kind: ResearchNodeKind.Defense)),

            // The mage tower is the church's second level. It sits three steps out, past the monks, so its five elements can fan around it;
            // the skills of an element go on along the element's own branch.
            new ResearchBranchDefinition("Magic", ResearchLinkDirection.NorthWest, new ResearchBranchEntry[]
            {
                Node(ResearchId.MageTower, "Mage Tower", "Opens magic research. Requires the Mage Tower, the second level of the Church.", 20, null, true, BuildingType.Church, 2, kind: ResearchNodeKind.Special),
                Branch("Chaos Magic", ResearchLinkDirection.SouthWest,
                    Node(ResearchId.MagicDark, "Chaos Magic", "Opens chaos magic research.", 15, kind: ResearchNodeKind.Special),
                    Node(ResearchId.Polymorph1, "Polymorph I", "Unlocks the Polymorph spell: it turns one enemy into a harmless pig for 8 seconds. Does not work on bosses. Equip it in a magic slot.", 25, new AbilityUnlockResearchEffect { Kind = AbilityKind.Polymorph }, kind: ResearchNodeKind.Attack)),
                Branch("Lightning Magic", ResearchLinkDirection.West,
                    Node(ResearchId.MagicLightning, "Lightning Magic", "Opens lightning magic research.", 15, kind: ResearchNodeKind.Special),
                    Node(ResearchId.LightningStrike1, "Lightning Strike I", "Unlocks the Lightning Strike spell: it hits one enemy. Equip it in a magic slot.", 25, new AbilityUnlockResearchEffect { Kind = AbilityKind.Lightning }, kind: ResearchNodeKind.Attack),
                    Node(ResearchId.ChainLightning1, "Chain Lightning I", "Unlocks the Chain Lightning spell: it hits an enemy and jumps on to up to three more nearby, weaker each time. Equip it in a magic slot. Requires the Mage Tower II, the third level of the Church.", 40, new AbilityUnlockResearchEffect { Kind = AbilityKind.ChainLightning }, true, BuildingType.Church, 3, kind: ResearchNodeKind.Attack)),
                Branch("Ice Magic", ResearchLinkDirection.NorthWest,
                    Node(ResearchId.MagicIce, "Ice Magic", "Opens ice magic research.", 15, kind: ResearchNodeKind.Special),
                    Node(ResearchId.IceFreeze1, "Freeze I", "Unlocks the Freeze spell. Equip it in a magic slot.", 25, new AbilityUnlockResearchEffect { Kind = AbilityKind.Freeze }, kind: ResearchNodeKind.Attack),
                    Node(ResearchId.IceWall1, "Ice Wall I", "Unlocks the Ice Wall spell: a line of ice crystals blocks the way. Each one breaks after two hits, the rest melt in 15 seconds. Equip it in a magic slot. Requires the Mage Tower II, the third level of the Church.", 40, new AbilityUnlockResearchEffect { Kind = AbilityKind.IceWall }, true, BuildingType.Church, 3, kind: ResearchNodeKind.Defense)),
                Branch("Light Magic", ResearchLinkDirection.North,
                    Node(ResearchId.MagicLight, "Light Magic", "Opens light magic research.", 15, kind: ResearchNodeKind.Special)),
                Branch("Fire Magic", ResearchLinkDirection.NorthEast,
                    Node(ResearchId.MagicFire, "Fire Magic", "Opens fire magic research.", 15, kind: ResearchNodeKind.Special),
                    Branch("Fire", ResearchLinkDirection.North,
                        Node(ResearchId.Fire1, "Fire I", "Fire damage +1.", 10, new FireDamageResearchEffect { Value = 1 }, kind: ResearchNodeKind.Attack),
                        Node(ResearchId.Fire2, "Fire II", "Fire damage +1.", 20, new FireDamageResearchEffect { Value = 1 }, kind: ResearchNodeKind.Attack),
                        Node(ResearchId.Fire3, "Fire III", "Fire damage +1.", 40, new FireDamageResearchEffect { Value = 1 }, kind: ResearchNodeKind.Attack),
                        Node(ResearchId.Fire4, "Fire IV", "Fire damage +1.", 80, new FireDamageResearchEffect { Value = 1 }, kind: ResearchNodeKind.Attack),
                        Node(ResearchId.Fire5, "Fire V", "Fire damage +1.", 160, new FireDamageResearchEffect { Value = 1 }, kind: ResearchNodeKind.Attack))),
                Branch("Mana", ResearchLinkDirection.WestNorthWest,
                    Node(ResearchId.ManaFlow1, "Mana Flow I", "Brings 1 mana every 3 seconds while a wave is on.", 25, new ManaIncomeResearchEffect { Value = 1 }),
                    Branch("Mana Flow", ResearchLinkDirection.West,
                        Node(ResearchId.ManaFlow2, "Mana Flow II", "Brings 1 more mana every 3 seconds while a wave is on. Requires the Mage Tower II, the third level of the Church.", 40, new ManaIncomeResearchEffect { Value = 1 }, true, BuildingType.Church, 3),
                        Node(ResearchId.ManaFlow3, "Mana Flow III", "Brings 1 more mana every 3 seconds while a wave is on. Requires the Mage Tower II, the third level of the Church.", 60, new ManaIncomeResearchEffect { Value = 1 }, true, BuildingType.Church, 3)))
            }, 3),

            // One branch per tower: its root needs the town building, then come its upgrades and,
            // down the middle, the bonuses for that tower kind only.
            // The upgrade configs of the tower nodes are assigned in the catalog asset.
            TowerBranch("Archer Tower", ResearchLinkDirection.NorthEast, TowerKind.Archer,
                Node(ResearchId.ArcherTower, "Archer Tower", "Opens archer tower research. Requires Archer Tower.", 5, null, true, BuildingType.ArcherTower, 1, kind: ResearchNodeKind.Special),
                ResearchId.ArcherDamage,
                Branch("Archer Tower II", ResearchLinkDirection.North,
                    Node(ResearchId.ArcherTower2, "Archer Tower II", "Archer towers can be upgraded to level 2: they shoot two arrows at two different enemies. Requires the second level of the Archer Tower.", 30, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.ArcherTower, 2, kind: ResearchNodeKind.Special),
                    Branch("Micro Stun", ResearchLinkDirection.NorthEast,
                        Node(ResearchId.MicroStun1, "Micro Stun I", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 10, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun2, "Micro Stun II", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 10, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun3, "Micro Stun III", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 15, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun4, "Micro Stun IV", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 15, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun5, "Micro Stun V", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 20, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun6, "Micro Stun VI", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 25, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun7, "Micro Stun VII", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 25, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun8, "Micro Stun VIII", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 30, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun9, "Micro Stun IX", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 35, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun10, "Micro Stun X", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 40, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun11, "Micro Stun XI", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 45, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun12, "Micro Stun XII", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 50, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun13, "Micro Stun XIII", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 55, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun14, "Micro Stun XIV", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 60, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.MicroStun15, "Micro Stun XV", "Arrows of level 2 and 3 archer towers get +5% chance to stun an enemy for 0.5 seconds.", 65, Stat(TowerKind.Archer, TowerStat.StunChance, 0.05f), kind: ResearchNodeKind.Attack)),
                    Node(ResearchId.ArcherTower3, "Archer Tower III", "Archer towers can be upgraded to level 3: volleys of three stronger arrows at three different enemies. Requires the third level of the Archer Tower.", 55, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.ArcherTower, 3, kind: ResearchNodeKind.Special))),

            TowerBranch("Ice Tower", ResearchLinkDirection.East, TowerKind.Ice,
                Node(ResearchId.IceTower, "Ice Tower", "Opens ice tower research. Requires Ice Tower.", 10, null, true, BuildingType.IceTower, 1, kind: ResearchNodeKind.Special),
                ResearchId.IceDamage,
                Branch("Ice Tower II", ResearchLinkDirection.NorthEast,
                    Node(ResearchId.IceTower2, "Ice Tower II", "Ice towers can be upgraded to level 2: more damage and a longer reach. Requires the second level of the Ice Tower.", 40, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.IceTower, 2, kind: ResearchNodeKind.Special),
                    Branch("Ice Area", ResearchLinkDirection.East,
                        Node(ResearchId.IceArea1, "Area Radius I", "Ice towers of every level freeze a 15% wider area.", 50, Stat(TowerKind.Ice, TowerStat.AreaRadius, 0.15f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.IceArea2, "Area Radius II", "Ice towers of every level freeze a 15% wider area.", 70, Stat(TowerKind.Ice, TowerStat.AreaRadius, 0.15f), kind: ResearchNodeKind.Attack),
                        Node(ResearchId.IceArea3, "Area Radius III", "Ice towers of every level freeze a 15% wider area.", 90, Stat(TowerKind.Ice, TowerStat.AreaRadius, 0.15f), kind: ResearchNodeKind.Attack)),
                    Node(ResearchId.IceTower3, "Ice Tower III", "Ice towers can be upgraded to level 3: a freezing beam that strongly slows the target and every enemy around it. Requires the third level of the Ice Tower.", 60, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.IceTower, 3, kind: ResearchNodeKind.Special))),

            // The fire tower grows in a line, each level needs the same level of the town building;
            // every level has its own bonus chain to the side.
            new ResearchBranchDefinition("Fire Tower", ResearchLinkDirection.SouthEast, new ResearchBranchEntry[]
            {
                Node(ResearchId.FireTower, "Fire Tower", "Opens fire tower research. Requires Fire Tower.", 10, null, true, BuildingType.FireTower, 1, kind: ResearchNodeKind.Special),
                Bonuses("Fire Tower", ResearchLinkDirection.East, TowerKind.Fire, ResearchId.FireTowerDamage),
                Node(ResearchId.FireTower2, "Combustion Tower", "Fire towers can be upgraded to level 2 and set enemies on fire. Requires the Combustion Tower, the second level of the Fire Tower.", 40, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.FireTower, 2, kind: ResearchNodeKind.Special),
                Branch("Burn", ResearchLinkDirection.East,
                    Node(ResearchId.FireBurnDamage1, "Burn Damage I", "Burns set by fire towers deal 25% more damage.", 30, Stat(TowerKind.Fire, TowerStat.BurnDamage, 0.25f), kind: ResearchNodeKind.Attack),
                    Node(ResearchId.FireBurnDamage2, "Burn Damage II", "Burns set by fire towers deal 25% more damage.", 45, Stat(TowerKind.Fire, TowerStat.BurnDamage, 0.25f), kind: ResearchNodeKind.Attack),
                    Node(ResearchId.FireBurnDuration1, "Burn Duration I", "Burns set by fire towers last 25% longer.", 55, Stat(TowerKind.Fire, TowerStat.BurnDuration, 0.25f), kind: ResearchNodeKind.Attack),
                    Node(ResearchId.FireBurnDuration2, "Burn Duration II", "Burns set by fire towers last 25% longer.", 70, Stat(TowerKind.Fire, TowerStat.BurnDuration, 0.25f), kind: ResearchNodeKind.Attack)),
                Node(ResearchId.FireTower3, "Inferno Tower", "Fire towers can be upgraded to level 3: their fireballs explode and set every enemy around on fire. Requires the Inferno Tower, the third level of the Fire Tower.", 60, new TowerUpgradeUnlockResearchEffect(), true, BuildingType.FireTower, 3, kind: ResearchNodeKind.Special),
                Branch("Area", ResearchLinkDirection.East,
                    Node(ResearchId.FireArea1, "Area Radius I", "Fire tower explosions are 15% wider.", 50, Stat(TowerKind.Fire, TowerStat.AreaRadius, 0.15f), kind: ResearchNodeKind.Attack),
                    Node(ResearchId.FireArea2, "Area Radius II", "Fire tower explosions are 15% wider.", 70, Stat(TowerKind.Fire, TowerStat.AreaRadius, 0.15f), kind: ResearchNodeKind.Attack),
                    Node(ResearchId.FireArea3, "Area Radius III", "Fire tower explosions are 15% wider.", 90, Stat(TowerKind.Fire, TowerStat.AreaRadius, 0.15f), kind: ResearchNodeKind.Attack))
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
            ResearchNodeKind kind = ResearchNodeKind.Normal) =>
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
                kind);
    }
}
