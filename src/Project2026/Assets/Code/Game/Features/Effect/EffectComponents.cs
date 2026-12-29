using Code.Game.StaticData.Configs;
using Entitas;

namespace Code.Game.Features.Effect
{
    [Game] public class EffectCheckRequest : IComponent { }
    [Game] public class Effect : IComponent { }
    [Game] public class Stackable : IComponent { }

    [Game] public class CombustionEffect : IComponent { public EntityConfig Value; }
    [Game] public class CombustionDuration : IComponent { public float Value; }
    [Game] public class CombustionCoolDown : IComponent { public float Value; }

    [Game] public class ChillEffect : IComponent { public EntityConfig Value; }
    [Game] public class ChillDuration : IComponent { public float Value; }

    [Game] public class FreezeEffect : IComponent { public EntityConfig Value; }
    [Game] public class FreezeDuration : IComponent { public float Value; }

    [Game] public class BlindEffect : IComponent { public EntityConfig Value; }
    [Game] public class BlindDuration : IComponent { public float Value; }
    [Game] public class BlindImmunity : IComponent { public float Value; } // on the effect: seconds after it when the unit cannot be blinded again
    [Game] public class BlindRecovery : IComponent { } // effect entity that counts those seconds down

    [Game] public class ShockEffect : IComponent { public EntityConfig Value; }
    [Game] public class ShockDuration : IComponent { public float Value; }
    [Game] public class ShockPower : IComponent { public float Value; } // on the effect: fraction added to the damage the unit takes

    [Game] public class MicroStunEffect : IComponent { public EntityConfig Value; } // on a tower: its projectiles may stun, the chance is TowerResearchBonus.StunChance
    [Game] public class MicroStunDuration : IComponent { public float Value; }

    // Frames of a timed effect on a unit (ice of the freeze, frost of the chill), played by DurationViewSystem.
    // Time is how long the view has been shown.
    [Game] public class DurationView : IComponent
    {
        public UnityEngine.Sprite[] Grow;
        public UnityEngine.Sprite[] Hold;
        public UnityEngine.Sprite[] Break;
        public float GrowTime;
        public float BreakTime;
        public float HoldFps;
        public float Scale;
        public float Time;
    }
}