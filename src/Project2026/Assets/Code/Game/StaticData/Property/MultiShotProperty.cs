using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class MultiShotProperty : EntityProperty
    {
        [Tooltip("Projectiles per attack. Each takes its own target; when there are not enough, the rest hit the main one.")]
        [field: SerializeField] public int Count { get; private set; } = 2;

        protected override void Add(GameEntity entity) => entity.ReplaceMultiShot(Count);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasMultiShot)
                entity.RemoveMultiShot();
        }
    }
}
