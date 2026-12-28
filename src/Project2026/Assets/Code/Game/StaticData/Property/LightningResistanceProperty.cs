using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class LightningResistanceProperty : EntityProperty
    {
        [field: SerializeField] public int Resistance { get; private set; }

        protected override void Add(GameEntity entity)
        {
            if (!entity.hasLightningResistance)
                entity.AddLightningResistance(Resistance);
        }

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasLightningResistance)
                entity.RemoveLightningResistance();
        }

        protected override void Replace(GameEntity entity)
        {
            if (entity.hasLightningResistance)
                entity.ReplaceLightningResistance(Resistance);
        }
    }
}