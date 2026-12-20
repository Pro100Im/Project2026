using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>
    /// Effect spawned at the point a spell is cast on (AbilityCastSystem). It gets the spell's radius as AreaRadius.
    /// </summary>
    [Serializable]
    public class AbilityCastEffectProperty : EntityProperty
    {
        [field: SerializeField] public EntityConfig Config { get; private set; }

        protected override void Add(GameEntity entity) => entity.ReplaceAbilityCastEffect(Config);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasAbilityCastEffect)
                entity.RemoveAbilityCastEffect();
        }
    }
}
