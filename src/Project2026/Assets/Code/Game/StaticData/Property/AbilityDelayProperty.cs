using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>The spell hits some time after the cast (AbilityDelaySystem).</summary>
    [Serializable]
    public class AbilityDelayProperty : EntityProperty
    {
        [Tooltip("Seconds from the cast to the hit.")]
        [field: SerializeField, Min(0f)] public float Duration { get; private set; } = 0.9f;

        [Tooltip("Appears at the point of the cast at once; should last as long as the delay.")]
        [field: SerializeField] public EntityConfig Effect { get; private set; }

        protected override void Add(GameEntity entity) => entity.ReplaceAbilityDelay(Duration, Effect);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasAbilityDelay)
                entity.RemoveAbilityDelay();
        }
    }
}
