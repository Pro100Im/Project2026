using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>
    /// The hit of the spell jumps from unit to unit (AbilityChainSystem). Goes together with AbilitySingleTargetProperty,
    /// which picks the first one.
    /// </summary>
    [Serializable]
    public class AbilityChainProperty : EntityProperty
    {
        [Tooltip("Units hit by one cast, the first one included.")]
        [field: SerializeField, Range(1, 15)] public int MaxTargets { get; private set; } = 4; // 15 ids fit in AbilityChainState
        [Tooltip("How far the next unit can be from the last one, cells.")]
        [field: SerializeField] public float JumpRadius { get; private set; } = 3f;
        [Tooltip("Seconds between the jumps.")]
        [field: SerializeField] public float JumpDelay { get; private set; } = 0.1f;
        [Tooltip("Fraction of the damage lost on every jump.")]
        [field: SerializeField, Range(0f, 1f)] public float Falloff { get; private set; } = 0.2f;
        [Tooltip("Effect on every unit but the first one: that one gets the cast effect.")]
        [field: SerializeField] public EntityConfig HitEffect { get; private set; }

        protected override void Add(GameEntity entity) =>
            entity.ReplaceAbilityChain(MaxTargets, JumpRadius, JumpDelay, Falloff, HitEffect);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasAbilityChain)
                entity.RemoveAbilityChain();
        }
    }
}
