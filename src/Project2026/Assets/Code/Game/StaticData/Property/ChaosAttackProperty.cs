using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class ChaosAttackProperty : EntityProperty
    {
        [Tooltip("Damage of one hit; a beam makes many of them, see BeamAttackProperty.")]
        [field: SerializeField] public int Damage { get; private set; }

        protected override void Add(GameEntity entity) => entity.ReplaceChaosDamage(Damage);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasChaosDamage)
                entity.RemoveChaosDamage();
        }
    }
}
