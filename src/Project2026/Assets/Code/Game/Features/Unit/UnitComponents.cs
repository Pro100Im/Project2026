using Code.Game.Features.Target.Services;
using Code.Game.StaticData.Configs;
using Entitas;
using UnityEngine;

namespace Code.Game.Features.Unit
{
    [Game] public class Unit : IComponent { }
    [Game] public class UnitKindComponent : IComponent { public UnitKind Value; }
    [Game] public class UnitSlot : IComponent { public int Value; }
    [Game] public class UnitSlotAvailable : IComponent { }
    [Game] public class DefaultUnitConfig : IComponent { public EntityConfig Value; }
    [Game] public class ResolvedUnitConfig : IComponent { public EntityConfig Value; }
    [Game] public class UnitIcon : IComponent { public Sprite Value; }
    [Game] public class UnitSlotPrice : IComponent { public int Value; }
    [Game] public class UnitSize : IComponent { public Vector2Int Value; }
    [Game] public class UnitAnchorPoint : IComponent { public Vector3 Value; }
    [Game] public class UnitRadius : IComponent { public float Value; }
    [Game] public class UnitUpgradesApplied : IComponent { }

    [Meta] public class UnitRangeShowed : IComponent { }
    [Meta] public class UnitSelectedView : IComponent { }
    [Meta] public class UnitRangeViewComponent : IComponent { public UnitRangeView Value; }
}

public enum UnitKind
{
    Knight,
    Archer,
    Pawn,
    Monk,
    Paladin
}