using Code.Game.Features.NightLight;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>
    /// The tower attacks with a beam instead of a projectile (BeamSystem): it burns one target for Duration seconds,
    /// hits every TickInterval, and every hit in a row on the same target is stronger, from x1 to x MaxScale (chaos damage only).
    /// With AreaAttackProperty (cells) and ChillEffectProperty next to it the beam also hits and chills everyone around the target.
    /// With Pierce above 0 it is a ray instead: one hit at once on everyone on the line from the tower through the target to the edge
    /// of the range, after which the ray stays where it is and only thins out for Duration seconds.
    /// Keep Duration equal to the length of the Shot clip of TowerAnimationProperty (frames / ShotFps).
    /// </summary>
    [Serializable]
    public class BeamAttackProperty : EntityProperty
    {
        [field: SerializeField] public float Duration { get; private set; } = 1f;
        [field: SerializeField] public float TickInterval { get; private set; } = 1f / 6f;
        [field: SerializeField] public float MaxScale { get; private set; } = 2.5f;
        [Tooltip("Thickness of the beam, world units.")]
        [field: SerializeField] public float Width { get; private set; } = 0.32f;
        [Tooltip("Where the beam starts, from the tower position; mirrored when the tower looks left.")]
        [field: SerializeField] public Vector2 Offset { get; private set; }
        [Tooltip("Night light at the burning end of the beam.")]
        [field: SerializeField] public LightSourceShape Light { get; private set; }
        [Tooltip("Row of the beam atlas: 0 chaos, 1 ice, 2 light (see make_beam in generate_chaos_tower_anim.py).")]
        [field: SerializeField] public int Style { get; private set; }
        [Tooltip("The tower sprite turns left and right after the target.")]
        [field: SerializeField] public bool FacesTarget { get; private set; } = true;

        [Tooltip("Above 0: a ray through every enemy on its line; half the width of that line, world units.")]
        [field: SerializeField, Min(0f)] public float Pierce { get; private set; }

        protected override void Add(GameEntity entity) =>
            entity.ReplaceBeamAttack(Duration, TickInterval, MaxScale, Width, Offset, Light, Style, FacesTarget, Pierce);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasBeamAttack)
                entity.RemoveBeamAttack();
        }
    }
}
