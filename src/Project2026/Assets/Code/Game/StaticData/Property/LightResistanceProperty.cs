using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class LightResistanceProperty : EntityProperty
    {
        [field: SerializeField] public int Resistance { get; private set; }

        protected override void Add(GameEntity entity)
        {
            if (!entity.hasLightResistance)
                entity.AddLightResistance(Resistance);
        }

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasLightResistance)
                entity.RemoveLightResistance();
        }

        protected override void Replace(GameEntity entity)
        {
            if (entity.hasLightResistance)
                entity.ReplaceLightResistance(Resistance);
        }
    }
}