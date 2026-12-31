using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>The spell hits burning units only and sets off their burns (AbilityIgniteSystem).</summary>
    [Serializable]
    public class AbilityIgniteProperty : EntityProperty
    {
        [Tooltip("Of the damage of the whole burn, however long it has burned already.")]
        [field: SerializeField, Min(0f)] public float Multiplier { get; private set; } = 3f;

        [Tooltip("Appears on every unit whose burn is set off.")]
        [field: SerializeField] public EntityConfig HitEffect { get; private set; }

        protected override void Add(GameEntity entity) => entity.ReplaceAbilityIgnite(Multiplier, HitEffect);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasAbilityIgnite)
                entity.RemoveAbilityIgnite();
        }
    }
}
