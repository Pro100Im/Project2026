using Code.Game.Features.Town;
using Code.Game.StaticData.Configs;
using Entitas;
using UnityEngine;

namespace Code.Game.Features.Research
{
    [Game, Town] public class ResearchNode : IComponent { }
    [Game, Town] public class ResearchBonus : IComponent { }
    [Game, Town] public class ResearchIdComponent : IComponent { public ResearchId Value; }
    [Game, Town] public class ResearchLevel : IComponent { public int Value; }
    [Game, Town] public class ResearchMaxLevel : IComponent { public int Value; }
    [Game, Town] public class ResearchStartingLevel : IComponent { public int Value; }
    [Game, Town] public class ResearchCost : IComponent { public int Value; }
    // Levels from the second one; ResearchCost and the required building belong to the first.
    [Town] public class ResearchNextLevels : IComponent { public ResearchLevelDefinition[] Value; }
    [Game, Town] public class ResearchParent : IComponent { public ResearchId Value; }
    [Town] public class ResearchDirection : IComponent { public ResearchLinkDirection Value; }
    // Steps of the link to the parent when it is longer than one.
    [Town] public class ResearchLinkLength : IComponent { public int Value; }
    [Town] public class ResearchKind : IComponent { public ResearchNodeKind Value; }
    [Game, Town] public class ResearchRequiredBuilding : IComponent { public BuildingType Value; }
    [Game, Town] public class ResearchRequiredBuildingLevel : IComponent { public int Value; }

    [Game, Town] public class ResearchFireBonus : IComponent { public int Value; }
    [Game, Town] public class ResearchResistanceBonus : IComponent { public int Value; }
    [Game, Town] public class ResearchGoldBonus : IComponent { public float Value; }
    [Game, Town] public class ResearchManaBonus : IComponent { public int Value; }
    [Game, Town] public class ResearchPigBonus : IComponent { public float Value; }
    [Game, Town] public class ResearchBlockBonus : IComponent { public float Value; }
    [Game, Town] public class ResearchStunBonus : IComponent { public float Value; }
    [Game, Town] public class ResearchKnightUnlock : IComponent
    {
        public EntityConfig Config;
        public int Priority;
    }

    [Game, Town] public class ResearchUnitSlotUnlock : IComponent { public UnitKind Value; }
    [Game, Town] public class ResearchAbilityUnlock : IComponent { public AbilityKind Value; }
    [Game, Town] public class ResearchTowerUpgradeUnlock : IComponent { public EntityConfig Value; }
    [Game, Town] public class ResearchTowerStat : IComponent
    {
        public TowerKind Kind;
        public TowerStat Stat;
        public float Value;
    }

    // Sum of the owned stat researches of one tower kind; lives on the TowerOption entity of that kind.
    [Game] public class TowerResearchBonus : IComponent
    {
        public float Damage;
        public float AttackSpeed;
        public float Range;
        public float Discount;
        public float BurnDamage;
        public float BurnDuration;
        public float AreaRadius;
        public float StunChance;
    }
    [Game, Town] public class ResearchUnitUpgrade : IComponent
    {
        public UnitKind Kind;
        public EntityConfig Config; // extra properties applied to every spawned unit of the kind
    }

    [Game, Town] public class FireDamageBonus : IComponent { public int Value; }
    [Game, Town] public class GoldIncomeBonus : IComponent { public float Value; }
    [Game, Town] public class KnightBlockBonus : IComponent { public float Value; }
    // Chance (0..1) of a paladin's blow to stun.
    [Game] public class PaladinStunBonus : IComponent { public float Value; }
    // Mana that every income interval of a running wave brings; the timer counts towards the next one.
    [Game] public class ManaIncomeBonus : IComponent { public int Value; }
    [Game] public class ManaIncomeTimer : IComponent { public float Value; }
    // Chance (0..1) of one extra pig in every wave; the wave entity keeps the number of the last wave that rolled it.
    [Game] public class BonusPigChance : IComponent { public float Value; }
    [Game] public class BonusPigRolledWave : IComponent { public int Value; }
    [Game, Town] public class UnlockedKnight : IComponent { public EntityConfig Value; }

    [Town] public class ResearchTitle : IComponent { public string Value; }
    [Town] public class ResearchDescription : IComponent { public string Value; }
    [Town] public class ResearchIcon : IComponent { public Sprite Value; }
    [Town] public class ResearchNodePosition : IComponent { public Vector2 Value; }
    [Town] public class ResearchNodeStateComponent : IComponent { public ResearchNodeState Value; }

    [Town] public class TownResearchMenuComponent : IComponent { public Code.Meta.Features.Town.TownResearchMenu Value; }
    [Town] public class TownResearchMenuOpened : IComponent { }

    [Input] public class TownResearchMenuToggleRequested : IComponent { }
    [Input] public class TownResearchMenuCloseRequested : IComponent { }
    [Input] public class TownResearchPurchaseRequested : IComponent { public ResearchId Value; }
}

// Saves store the names and the catalog the numbers, so members are never renamed, removed or reordered.
// Gold2-5 and the other old chains are now levels of their first node, and EliteKnight gave its place to Paladin:
// ResearchSaveMigration still reads them.
public enum ResearchId
{
    None,
    Knights,
    VeteranKnight,
    EliteKnight,
    Block1,
    Block2,
    Block3,
    Block4,
    Block5,
    Gold1,
    Gold2,
    Gold3,
    Gold4,
    Gold5,
    Fire1,
    Fire2,
    Fire3,
    Fire4,
    Fire5,
    Defense1,
    Defense2,
    Defense3,
    Defense4,
    Defense5,
    Archers,
    Pawns,
    IceTower,
    FireTower,
    Monks,
    MonkSelfHeal,
    MonkSmite,
    ArcherTower,
    ArcherTower2,
    IceTower2,
    FireTower2,
    FireTower3,
    ArcherDamage,
    ArcherSpeed,
    ArcherRange,
    ArcherDiscount,
    IceDamage,
    IceSpeed,
    IceRange,
    IceDiscount,
    FireTowerDamage,
    FireTowerSpeed,
    FireTowerRange,
    FireTowerDiscount,
    MageTower,
    MagicFire,
    MagicIce,
    MagicLightning,
    MagicDark, // Chaos Magic in the game: saves store the name, so it cannot be renamed
    MagicLight,
    IceFreeze1,
    FireBurnDamage1,
    FireBurnDamage2,
    FireBurnDuration1,
    FireBurnDuration2,
    FireArea1,
    FireArea2,
    FireArea3,
    ChaosTower,
    ChaosTower2,
    ChaosTower3,
    ChaosDamage,
    ChaosSpeed,
    ChaosRange,
    ChaosDiscount,
    IceTower3,
    IceArea1,
    IceArea2,
    IceArea3,
    ArcherTower3,
    LightningStrike1,
    ChainLightning1,
    ManaFlow1,
    ManaFlow2,
    ManaFlow3,
    BonusPig1,
    BonusPig2,
    BonusPig3,
    BonusPig4,
    BonusPig5,
    LightTower,
    LightTower2,
    LightTower3,
    LightDamage,
    LightSpeed,
    LightRange,
    LightDiscount,
    LightningTower,
    LightningTower2,
    LightningTower3,
    LightningDamage,
    LightningSpeed,
    LightningRange,
    LightningDiscount,
    MicroStun1,
    MicroStun2,
    MicroStun3,
    MicroStun4,
    MicroStun5,
    MicroStun6,
    MicroStun7,
    MicroStun8,
    MicroStun9,
    MicroStun10,
    MicroStun11,
    MicroStun12,
    MicroStun13,
    MicroStun14,
    MicroStun15,
    IceWall1,
    Polymorph1,
    Meteor1,
    Ignite1,
    Paladin,
    PaladinStun
}

public enum TowerStat
{
    Damage,      // fraction added to the damage a tower deals
    AttackSpeed, // fraction added to the attack rate
    Range,       // fraction added to the attack range
    Discount,    // fraction taken off build and upgrade prices
    BurnDamage,  // fraction added to the damage of the burns a tower sets
    BurnDuration,// fraction added to the time those burns last
    AreaRadius,  // fraction added to the radius of a tower's area attack
    StunChance   // chance (0..1) of a projectile to stun, for towers with MicroStunEffect
}

/// <summary>What a research is about; the tree draws each kind in its own frame.</summary>
public enum ResearchNodeKind
{
    Normal,   // circle
    Attack,   // diamond
    Defense,  // shield
    Special   // polygon: unlocks of units, towers and the like
}

public enum ResearchNodeState
{
    Locked,
    Available,
    Unaffordable,
    Owned
}

public enum ResearchLinkDirection
{
    East,
    NorthEast,
    North,
    NorthWest,
    West,
    SouthWest,
    South,
    SouthEast,
    SouthSouthEast,
    WestNorthWest,
    SouthSouthWest // new ones go last: the catalog asset stores the numbers
}
