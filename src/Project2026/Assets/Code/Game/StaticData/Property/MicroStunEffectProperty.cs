using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class MicroStunEffectProperty : EntityProperty
    {
        [field: SerializeField] public EntityConfig Config { get; private set; }

        protected override void Add(GameEntity entity) => entity.ReplaceMicroStunEffect(Config);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasMicroStunEffect)
                entity.RemoveMicroStunEffect();
        }
    }
}
