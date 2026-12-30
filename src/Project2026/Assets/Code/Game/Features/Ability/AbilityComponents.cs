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
    // The hit of a single target spell jumps on, each time to the closest unit it has not hit yet (see AbilityChainProperty).
    [Game] public class AbilityChain : IComponent
    {
        public int MaxTargets;   // together with the first one
        public float JumpRadius; // cells
        public float JumpDelay;
        public float Falloff;    // fraction of the damage lost on every jump
        public Code.Game.StaticData.Configs.EntityConfig HitEffect;
    }

    // On a cast, or the chain of a tower (ChainAttack), that has hit its first unit: where the chain is now. Mutated in place by AbilityChainSystem.
    [Game] public class AbilityChainState : IComponent
    {
        public float Timer;
        public int LastTargetId;
        public UnityEngine.Vector2 LastPoint;
        public Unity.Collections.FixedList64Bytes<int> HitIds;
    }

    // One jump of the chain, drawn by ChainArcRenderSystem.
    [Game] public class ChainArc : IComponent
    {
        public UnityEngine.Vector2 From;
        public UnityEngine.Vector2 To;
        public float Age;
        public int Seed;
    }

    // The spell hits nobody: it grows a line of barriers across the way of the enemies (AbilityBarrierCastSystem).
    [Game] public class AbilityBarrier : IComponent
    {
        public Code.Game.StaticData.Configs.EntityConfig Config;
        public int Length; // cells
    }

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
    Lightning,
    ChainLightning,
    IceWall,
    Polymorph // new kinds go last: saves and assets store the numbers
}
