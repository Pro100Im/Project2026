using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class LightningAttackProperty : EntityProperty
    {
        [field: SerializeField] public int Damage { get; private set; }

        protected override void Add(GameEntity entity) => entity.ReplaceLightningDamage(Damage);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasLightningDamage)
                entity.RemoveLightningDamage();
        }
    }
}
