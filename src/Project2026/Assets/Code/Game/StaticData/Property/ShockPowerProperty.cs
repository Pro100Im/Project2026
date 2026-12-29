using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class ShockPowerProperty : EntityProperty
    {
        [Tooltip("Fraction added to all damage the shocked unit takes.")]
        [field: SerializeField] public float Power { get; private set; }

        protected override void Add(GameEntity entity) => entity.ReplaceShockPower(Power);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasShockPower)
                entity.RemoveShockPower();
        }
    }
}
