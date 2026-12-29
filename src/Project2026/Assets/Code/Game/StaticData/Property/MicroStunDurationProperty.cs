using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class MicroStunDurationProperty : EntityProperty
    {
        [field: SerializeField] public float Duration { get; private set; }

        protected override void Add(GameEntity entity) => entity.ReplaceMicroStunDuration(Duration);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasMicroStunDuration)
                entity.RemoveMicroStunDuration();
        }
    }
}
