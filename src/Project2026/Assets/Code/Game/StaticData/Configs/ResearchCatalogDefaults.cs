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
                    Node(ResearchId.Archers, "Archers", "Unlocks archers. Requires Archery.", 10, new UnitSlotUnlockResearchEffect { Kind = UnitKind.Archer }, true, BuildingType.Archery, 1, kind: ResearchNodeKind.Special)),
                // The upgrade configs of the monk nodes are assigned in the catalog asset.
                Branch("Monks", ResearchLinkDirection.SouthWest,
                    Node(ResearchId.Monks, "Monks", "Unlocks monks, who heal wounded defenders. Requires Archery.", 15, new UnitSlotUnlockResearchEffect { Kind = UnitKind.Monk }, true, BuildingType.Archery, 1, kind: ResearchNodeKind.Special),
                    Node(ResearchId.MonkSelfHeal, "Self Heal", "Monks can heal themselves.", 30, new UnitUpgradeResearchEffect { Kind = UnitKind.Monk }, kind: ResearchNodeKind.Defense),
                    Node(ResearchId.MonkSmite, "Smite", "Monks attack enemies when nobody needs healing.", 60, new UnitUpgradeResearchEffect { Kind = UnitKind.Monk }, kind: ResearchNodeKind.Attack))),

            Branch("Gold", ResearchLinkDirection.East,
                Node(ResearchId.Gold1, "Gold I", "Gold income +20%.", 10, new GoldIncomeResearchEffect { Value = 0.2f }),
                Node(ResearchId.Gold2, "Gold II", "Gold income +20%.", 20, new GoldIncomeResearchEffect { Value = 0.2f }),
                Node(ResearchId.Gold3, "Gold III", "Gold income +20%.", 40, new GoldIncomeResearchEffect { Value = 0.2f }),
                Node(ResearchId.Gold4, "Gold IV", "Gold income +20%.", 80, new GoldIncomeResearchEffect { Value = 0.2f }),
                Node(ResearchId.Gold5, "Gold V", "Gold income +20%.", 160, new GoldIncomeResearchEffect { Value = 0.2f })),

            Branch("Fire", ResearchLinkDirection.North,
                Node(ResearchId.Fire1, "Fire I", "Fire damage +1.", 10, new FireDamageResearchEffect { Value = 1 }, kind: ResearchNodeKind.Attack),
                Node(ResearchId.Fire2, "Fire II", "Fire damage +1.", 20, new FireDamageResearchEffect { Value = 1 }, kind: ResearchNodeKind.Attack),
                Node(ResearchId.Fire3, "Fire III", "Fire damage +1.", 40, new FireDamageResearchEffect { Value = 1 }, kind: ResearchNodeKind.Attack),
                Node(ResearchId.Fire4, "Fire IV", "Fire damage +1.", 80, new FireDamageResearchEffect { Value = 1 }, kind: ResearchNodeKind.Attack),
                Node(ResearchId.Fire5, "Fire V", "Fire damage +1.", 160, new FireDamageResearchEffect { Value = 1 }, kind: ResearchNodeKind.Attack)),

            Branch("Defense", ResearchLinkDirection.South,
                Node(ResearchId.Defense1, "Defense I", "Defenders gain 4 resistance.", 10, new ResistanceResearchEffect { Value = 4 }, kind: ResearchNodeKind.Defense),
                Node(ResearchId.Defense2, "Defense II", "Defenders gain 4 resistance.", 20, new ResistanceResearchEffect { Value = 4 }, kind: ResearchNodeKind.Defense),
                Node(ResearchId.Defense3, "Defense III", "Defenders gain 4 resistance.", 40, new ResistanceResearchEffect { Value = 4 }, kind: ResearchNodeKind.Defense),
                Node(ResearchId.Defense4, "Defense IV", "Defenders gain 4 resistance.", 80, new ResistanceResearchEffect { Value = 4 }, kind: ResearchNodeKind.Defense),
                Node(ResearchId.Defense5, "Defense V", "Defenders gain 4 resistance.", 160, new ResistanceResearchEffect { Value = 4 }, kind: ResearchNodeKind.Defense)),

            Branch("Ice Tower", ResearchLinkDirection.NorthEast,
                Node(ResearchId.IceTower, "Ice Tower", "Unlocks the ice tower. Requires Towers.", 20, new TowerUnlockResearchEffect { Kind = TowerKind.Ice }, true, BuildingType.Towers, 1, kind: ResearchNodeKind.Special)),

            Branch("Fire Tower", ResearchLinkDirection.SouthEast,
                Node(ResearchId.FireTower, "Fire Tower", "Unlocks the fire tower. Requires Towers.", 20, new TowerUnlockResearchEffect { Kind = TowerKind.Fire }, true, BuildingType.Towers, 1, kind: ResearchNodeKind.Special))
        };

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
