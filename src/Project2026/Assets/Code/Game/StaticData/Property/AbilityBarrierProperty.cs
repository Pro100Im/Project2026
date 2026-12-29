using Code.Game.Features.Barrier;
using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>The spell hits nobody and grows a line of barriers across the way of the enemies (AbilityBarrierCastSystem).</summary>
    [Serializable]
    public class AbilityBarrierProperty : EntityProperty
    {
        [field: SerializeField] public EntityConfig Config { get; private set; }

        [Tooltip("Cells in the line.")]
        [field: SerializeField, Range(1, BarrierLine.MaxLength)] public int Length { get; private set; } = 5;

        protected override void Add(GameEntity entity) => entity.ReplaceAbilityBarrier(Config, Length);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasAbilityBarrier)
                entity.RemoveAbilityBarrier();
        }
    }
}
