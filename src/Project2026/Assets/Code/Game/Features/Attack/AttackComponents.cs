using Code.Game.Features.NightLight;
using Entitas;
using UnityEngine;

namespace Code.Game.Features.Attack
{
    [Game] public class AttackCooldown : IComponent { public float Value; }
    [Game] public class AttackDuration : IComponent { public float Value; }
    [Game] public class Range : IComponent { public float Value; }
    [Game] public class DetectionRange : IComponent { public float Value; }
    [Game] public class AimRangeLimit : IComponent { public Vector2 Center; public float Radius; } // homing projectile impact stays inside owner range circle
    [Game] public class RangeAttack : IComponent { }
    [Game] public class MeleeAttack : IComponent { }
    [Game] public class Attacking : IComponent { }
    [Game] public class AttackAnimStarted : IComponent { }
    [Game] public class AttackHitPending : IComponent { }
    [Game] public class AttackAvailable : IComponent { }
    [Game] public class Hitted : IComponent { }
    [Game] public class AttackDirectionComponent : IComponent { public AttackDirection Value; }
    [Game] public class AttackerPoint : IComponent { public Vector2 Value; }
    [Game] public class FirePointOffset : IComponent { public Vector3 Value; }
    [Game] public class RangeHit : IComponent { }
    [Game] public class AreaAttack : IComponent { public float Value; }
    [Game] public class MultiShot : IComponent { public int Value; } // on a tower: projectiles per attack, each at its own target while there are enough

    // On a tower: it burns its target with a beam instead of firing a projectile (see BeamAttackProperty).
    // AreaAttack, ChillEffect and BlindEffect on the same tower go to its beam: it then hits everyone around the target and carries the debuffs.
    [Game] public class BeamAttack : IComponent
    {
        public float Duration;
        public float TickInterval;
        public float MaxScale;
        public float Width;
        public Vector2 Offset;
        public LightSourceShape Light;
        public int Style;        // row of the beam atlas
        public bool FacesTarget; // the sprite is mirrored towards the target
        public float Pierce;     // above 0: a ray through everyone on its line, half width of that line in world units
    }

    // Beam entity: OwnerId, TargetId, Beam, optional AreaAttack, ChillEffect and BlindEffect. Mutated in place by BeamSystem, drawn by BeamRenderSystem.
    [Game] public class Beam : IComponent
    {
        public float Age;
        public int Hits;
        public int HitsInRow; // on the current target
        public Vector2 From;
        public Vector2 To;
    }

    // On a tower: its attack is chain lightning (see ChainAttackProperty). ShockEffect on the same tower goes to the chain.
    [Game] public class ChainAttack : IComponent
    {
        public int MaxTargets;   // together with the first one
        public float JumpRadius; // cells
        public float JumpDelay;
        public float Falloff;    // fraction of the damage lost on every jump
        public Vector2 Offset;   // where the lightning starts, from the tower position
        public Code.Game.StaticData.Configs.EntityConfig HitEffect;
    }

    public enum AttackDirection
    {
        Up,
        Down,
        Side
    }
}