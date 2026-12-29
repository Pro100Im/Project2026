using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class BlindEffectProperty : EntityProperty
    {
        [field: SerializeField] public EntityConfig Config { get; private set; }

        protected override void Add(GameEntity entity)
        {
            if (!entity.hasBlindEffect)
                entity.AddBlindEffect(Config);
        }

        protected override void Replace(GameEntity entity)
        {
            if (entity.hasBlindEffect)
                entity.ReplaceBlindEffect(Config);
        }

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasBlindEffect)
                entity.RemoveBlindEffect();
        }
    }
}
