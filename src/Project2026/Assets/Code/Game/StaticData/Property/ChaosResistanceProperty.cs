using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class ChaosResistanceProperty : EntityProperty
    {
        [field: SerializeField] public int Resistance { get; private set; }

        protected override void Add(GameEntity entity)
        {
            if (!entity.hasChaosResistance)
                entity.AddChaosResistance(Resistance);
        }

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasChaosResistance)
                entity.RemoveChaosResistance();
        }

        protected override void Replace(GameEntity entity)
        {
            if (entity.hasChaosResistance)
                entity.ReplaceChaosResistance(Resistance);
        }
    }
}