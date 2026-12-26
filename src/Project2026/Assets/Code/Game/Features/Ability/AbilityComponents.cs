using Entitas;

namespace Code.Game.Features.Ability
{
    public enum AbilityTargetType
    {
        Enemies,
        Allies,
        All
    }

    [Game] public class AbilitySelectRequest : IComponent { }
    [Game] public class AbilityCancelRequest : IComponent { }
    [Game] public class AbilityTargeting : IComponent { }
    [Game] public class AbilityCastRequest : IComponent { }
    [Game] public class AbilityRadius : IComponent { public float Value; }
    [Game] public class AbilityTargetFilter : IComponent { public AbilityTargetType Value; }
    // Hits one unit, the closest to the point of the cast, instead of everyone in the radius.
    [Game] public class AbilitySingleTarget : IComponent { }
    // Effect spawned at the point the spell is cast on.
    [Game] public class AbilityCastEffect : IComponent { public Code.Game.StaticData.Configs.EntityConfig Value; }

    [Game, Meta] public class AbilityRangeShowed : IComponent { }
    // The aiming marker in the scene: magic circle with the wand and the book.
    [Meta] public class AbilityAimViewComponent : IComponent { public Code.Game.Features.Ability.Views.AbilityAimView Value; }

    [Game] public class AbilitySlot : IComponent { public int Value; }
    [Game] public class AbilitySlotAvailable : IComponent { }
    [Game] public class AbilitySlotConfig : IComponent { public Code.Game.StaticData.Configs.EntityConfig Value; }
    [Game] public class AbilityIcon : IComponent { public UnityEngine.Sprite Value; }
    [Game] public class AbilitySelectSlot : IComponent { public int Value; }
    // Mana the cast costs: on the slot, then the select request, then the targeting entity.
    [Game] public class AbilityManaPrice : IComponent { public int Value; }
}

public enum AbilityKind
{
    Freeze,
    Lightning // new kinds go last: saves and assets store the numbers
}
