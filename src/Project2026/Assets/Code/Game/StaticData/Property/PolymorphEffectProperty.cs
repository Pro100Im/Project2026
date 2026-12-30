using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>The spell turns its target into what the config says (ApplyPolymorphEffectSystem).</summary>
    [Serializable]
    public class PolymorphEffectProperty : EntityProperty
    {
        [field: SerializeField] public EntityConfig Config { get; private set; }

        protected override void Add(GameEntity entity) => entity.ReplacePolymorphEffect(Config);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasPolymorphEffect)
                entity.RemovePolymorphEffect();
        }
    }
}
