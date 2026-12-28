using Code.Game.Features.Enemy;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class EnemyKindProperty : EntityProperty
    {
        [field: SerializeField] public EnemyKind Kind { get; private set; }

        protected override void Add(GameEntity entity)
        {
            if (!entity.hasEnemyKind)
                entity.AddEnemyKind(Kind);
        }

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasEnemyKind)
                entity.RemoveEnemyKind();
        }

        protected override void Replace(GameEntity entity)
        {
            if (entity.hasEnemyKind)
                entity.ReplaceEnemyKind(Kind);
        }
    }
}
