using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>
    /// The tower attacks with chain lightning instead of a projectile (ChainAttackHelper): it hits its target and the hit
    /// jumps on from enemy to enemy, weaker each time (AbilityChainSystem). Needs LightningAttackProperty for the damage;
    /// ShockEffectProperty next to it shocks everyone the chain hits.
    /// </summary>
    [Serializable]
    public class ChainAttackProperty : EntityProperty
    {
        [Tooltip("Units hit by one attack, the first one included.")]
        [field: SerializeField, Range(1, 15)] public int MaxTargets { get; private set; } = 3; // 15 ids fit in AbilityChainState
        [Tooltip("How far the next unit can be from the last one, cells.")]
        [field: SerializeField] public float JumpRadius { get; private set; } = 2.5f;
        [Tooltip("Seconds between the jumps.")]
        [field: SerializeField] public float JumpDelay { get; private set; } = 0.08f;
        [Tooltip("Fraction of the damage lost on every jump.")]
        [field: SerializeField, Range(0f, 1f)] public float Falloff { get; private set; } = 0.2f;
        [Tooltip("Where the lightning starts, from the tower position.")]
        [field: SerializeField] public Vector2 Offset { get; private set; }
        [Tooltip("Effect on every unit the chain hits.")]
        [field: SerializeField] public EntityConfig HitEffect { get; private set; }

        protected override void Add(GameEntity entity) =>
            entity.ReplaceChainAttack(MaxTargets, JumpRadius, JumpDelay, Falloff, Offset, HitEffect);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasChainAttack)
                entity.RemoveChainAttack();
        }
    }
}
