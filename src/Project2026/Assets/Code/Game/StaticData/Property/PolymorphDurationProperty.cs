using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class PolymorphDurationProperty : EntityProperty
    {
        [field: SerializeField] public float Duration { get; private set; }

        protected override void Add(GameEntity entity) => entity.ReplacePolymorphDuration(Duration);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasPolymorphDuration)
                entity.RemovePolymorphDuration();
        }
    }
}
