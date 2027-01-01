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
    [Game] public class MicroStunChance : IComponent { public float Value; } // on a unit with MicroStunEffect: chance (0..1) of its blow to stun
    [Game] public class MicroStunDuration : IComponent { public float Value; }

    [Game] public class PolymorphEffect : IComponent { public EntityConfig Value; }
    [Game] public class PolymorphDuration : IComponent { public float Value; }

    // On the effect: what the unit looks like while it lasts.
    [Game] public class PolymorphLook : IComponent
    {
        public UnityEngine.RuntimeAnimatorController Controller;
        public float VisualScale;
        public UnityEngine.Vector2 ViewOffset;    // the same as MovementOffset of a unit with this look
        public UnityEngine.Vector2 BoundsPosition;
        public UnityEngine.Vector2 BoundsScale;
        public float HpBarHeight;                 // of the bar over the unit
        public EntityConfig EndEffect;            // spawned when the unit turns back
    }

    // On the unit: its own look, put back when the effect ends or the view goes to the pool.
    [Game] public class PolymorphOrigin : IComponent
    {
        public UnityEngine.RuntimeAnimatorController Controller;
        public UnityEngine.Vector3 VisualScale;
        public UnityEngine.Vector3 BoundsPosition;
        public UnityEngine.Vector3 BoundsScale;
        public float HpBarHeight; // of the look it has now, read by HpBarRenderSystem
    }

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