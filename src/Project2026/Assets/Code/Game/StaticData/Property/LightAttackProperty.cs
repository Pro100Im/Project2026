using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class LightAttackProperty : EntityProperty
    {
        [field: SerializeField] public int Damage { get; private set; }
        [field: SerializeField] public EntityConfig HitEffect { get; private set; }

        protected override void Add(GameEntity entity)
        {
            if (!entity.hasLightDamageHitEffect)
                entity.AddLightDamageHitEffect(HitEffect);

            if (!entity.hasLightDamage)
                entity.AddLightDamage(Damage);
        }

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasLightDamageHitEffect)
                entity.RemoveLightDamageHitEffect();

            if (entity.hasLightDamage)
                entity.RemoveLightDamage();
        }

        protected override void Replace(GameEntity entity)
        {
            if (entity.hasLightDamageHitEffect)
                entity.ReplaceLightDamageHitEffect(HitEffect);

            if (entity.hasLightDamage)
                entity.ReplaceLightDamage(Damage);
        }
    }
}
