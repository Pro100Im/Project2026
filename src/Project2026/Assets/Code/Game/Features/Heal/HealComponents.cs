using Code.Game.StaticData.Configs;
using Entitas;

namespace Code.Game.Features.Heal
{
    [Game] public class Healer : IComponent { }
    [Game] public class HealAmount : IComponent { public int Value; }
    [Game] public class HealRange : IComponent { public float Value; }
    [Game] public class HealDetectionRange : IComponent { public float Value; }
    [Game] public class HealCooldown : IComponent { public float Value; }
    [Game] public class HealDuration : IComponent { public float Value; }
    [Game] public class HealAvailable : IComponent { }
    [Game] public class Healing : IComponent { } // the current attack action is a heal cast: plays the Heal animator state
    [Game] public class HealEffect : IComponent { public EntityConfig Value; }

    [Game] public class HealTargetId : IComponent { public int Value; }
    [Game] public class HealSlot : IComponent { } // the unit's SurroundSlot is a heal / retreat slot, combat slot systems skip it
    [Game] public class SelfHeal : IComponent { } // may pick itself as a heal target (research)

    [Game] public class HealCast : IComponent { }    // cast entity: OwnerId, TargetId, Cooldown, Duration
    [Game] public class HealRequest : IComponent { } // request entity: OwnerId, TargetId, HealAmount
}
