using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>What a unit looks like while it is polymorphed. The numbers come from the prefab and the config of that unit.</summary>
    [Serializable]
    public class PolymorphLookProperty : EntityProperty
    {
        [field: SerializeField] public RuntimeAnimatorController Controller { get; private set; }
        [field: SerializeField] public float VisualScale { get; private set; } = 1f;
        [Tooltip("The MovementOffset of a unit with this look.")]
        [field: SerializeField] public Vector2 ViewOffset { get; private set; }
        [Tooltip("The Bounds child of its prefab: where hits land.")]
        [field: SerializeField] public Vector2 BoundsPosition { get; private set; }
        [field: SerializeField] public Vector2 BoundsScale { get; private set; } = Vector2.one;
        [Tooltip("The MovementOffset (y) of its health bar.")]
        [field: SerializeField] public float HpBarHeight { get; private set; } = 0.5f;
        [Tooltip("Effect spawned when the unit turns back.")]
        [field: SerializeField] public EntityConfig EndEffect { get; private set; }

        protected override void Add(GameEntity entity) =>
            entity.ReplacePolymorphLook(Controller, VisualScale, ViewOffset, BoundsPosition, BoundsScale, HpBarHeight, EndEffect);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasPolymorphLook)
                entity.RemovePolymorphLook();
        }
    }
}
