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

    // One for each sprite renderer of the building's TownView, in the same order.
    [Town] public class TownRestIdleViews : IComponent { public TownRestIdleView[] Value; }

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

    [Town] public class TownBestiaryMenuComponent : IComponent { public Code.Meta.Features.Town.TownBestiaryMenu Value; }
    [Town] public class TownBestiaryMenuOpened : IComponent { }
    [Town] public class TownBestiaryPage : IComponent { public int Value; } // the open spread, from 0

    [Town] public class TownBestiaryDetailsComponent : IComponent { public Code.Meta.Features.Town.TownBestiaryDetails Value; }
    [Town] public class TownBestiaryDetailsIndex : IComponent { public int Value; } // BestiaryCatalog entry shown in full, absent while closed

    [Input] public class TownBestiaryMenuToggleRequested : IComponent { }
    [Input] public class TownBestiaryMenuCloseRequested : IComponent { }
    [Input] public class TownBestiaryPageRequested : IComponent { public int Direction; } // 1 forward, -1 back
    [Input] public class TownBestiaryDetailsRequested : IComponent { public int Index; }
    [Input] public class TownBestiaryDetailsCloseRequested : IComponent { }

    public struct TownRestIdleView
    {
        public int Idle; // in TownBuildingConfig.RestIdles, -1 when the sprite has none
        public int Frame; // the one shown now, -1 while the building rests
        public float Time; // below zero is what is left of the pause
    }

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
        ChaosTower,
        LightTower,
        LightningTower
    }

    public enum TownBuildSlotState
    {
        Built,
        Available,
        Unaffordable,
        Locked
    }
}
