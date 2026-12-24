using Code.Game.Features.NightLight;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>
    /// The tower attacks with a beam instead of a projectile (BeamSystem): it burns one target for Duration seconds,
    /// hits every TickInterval, and every hit in a row on the same target is stronger, from x1 to x MaxScale.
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

        protected override void Add(GameEntity entity) =>
            entity.ReplaceBeamAttack(Duration, TickInterval, MaxScale, Width, Offset, Light);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasBeamAttack)
                entity.RemoveBeamAttack();
        }
    }
}
