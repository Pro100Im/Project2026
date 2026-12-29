using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class BlindDurationProperty : EntityProperty
    {
        [field: SerializeField] public float Duration { get; private set; }

        protected override void Add(GameEntity entity)
        {
            if (!entity.hasBlindDuration)
                entity.AddBlindDuration(Duration);
        }

        protected override void Replace(GameEntity entity)
        {
            if (entity.hasBlindDuration)
                entity.ReplaceBlindDuration(Duration);
        }

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasBlindDuration)
                entity.RemoveBlindDuration();
        }
    }
}
