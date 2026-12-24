using Code.Game.Features.Town.Views;
using Code.Game.StaticData.Configs;
using Code.Meta.Features.Town;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town
{
    [Town] public class TownBuilding : IComponent { }
    [Town] public class TownBuildingType : IComponent { public BuildingType Value; }
    [Town] public class TownBuildingLevel : IComponent { public int Value; }
    [Town] public class TownBuildingMaxLevel : IComponent { public int Value; }
    [Town] public class TownBuildingConfigComponent : IComponent { public TownBuildingConfig Value; }
    [Town] public class TownViewComponent : IComponent { public TownView Value; }
    [Town] public class TownBuildingBuilt : IComponent { }
    [Town] public class TownBuildEffectTargets : IComponent { public List<Transform> Value; }

    [Town] public class TownBuildingWorkers : IComponent { public int Value; }
    [Town] public class TownProductionMultiplier : IComponent { public float Value; }
    [Town] public class TownProductionRemainder : IComponent { public float Value; }
    [Town] public class TownProductionCooldown : IComponent { public float Value; }
    [Town] public class TownResourceGained : IComponent { public int Value; }

    [Town] public class TownExchequer : IComponent { public TownExchequerView Value; }
    [Town] public class TownResources : IComponent { }
    [Town] public class TownGold : IComponent { public int Value; }
    [Town] public class TownStone : IComponent { public int Value; }
    [Town] public class TownCrystal : IComponent { public int Value; }
    [Town] public class TownWood : IComponent { public int Value; }
    [Town] public class TownKnowledge : IComponent { public int Value; }

    [Town] public class TownBuildMenuComponent : IComponent { public TownBuildMenu Value; }
    [Town] public class TownBuildMenuOpened : IComponent { }

    [Input] public class TownBuildMenuToggleRequested : IComponent { }
    [Input] public class TownBuildMenuCloseRequested : IComponent { }
    [Input] public class TownBuildRequested : IComponent { public BuildingType Value; }

    [Town] public class TownEquipmentMenuComponent : IComponent { public Code.Meta.Features.Town.TownEquipmentMenu Value; }
    [Town] public class TownEquipmentMenuOpened : IComponent { }

    [Input] public class TownEquipmentMenuToggleRequested : IComponent { }
    [Input] public class TownEquipmentMenuCloseRequested : IComponent { }
    [Input] public class TownEquipmentAssignRequested : IComponent
    {
        public int Slot;
        public UnitKind Kind;
    }
    [Input] public class TownEquipmentClearRequested : IComponent { public int Slot; }

    [Town] public class TownEquipmentSelectedSlot : IComponent
    {
        public EquipmentSection Section;
        public int Slot;
    }
    [Input] public class TownEquipmentSlotSelectRequested : IComponent
    {
        public EquipmentSection Section;
        public int Slot;
    }
    [Input] public class TownEquipmentAbilityAssignRequested : IComponent
    {
        public int Slot;
        public AbilityKind Kind;
    }
    [Input] public class TownEquipmentAbilityClearRequested : IComponent { public int Slot; }

    public enum EquipmentSection
    {
        Units,
        Abilities
    }

    public enum BuildingType
    {
        Houses,
        Barracks,
        GoldMine,
        StoneMine,
        CrystalMine,
        Sawmill,
        Church,
        Archery,
        Towers, // legacy: replaced by one building per tower, kept so saved values do not shift
        ArcherTower,
        IceTower,
        FireTower,
        ChaosTower
    }

    public enum TownBuildSlotState
    {
        Built,
        Available,
        Unaffordable,
        Locked
    }
}
