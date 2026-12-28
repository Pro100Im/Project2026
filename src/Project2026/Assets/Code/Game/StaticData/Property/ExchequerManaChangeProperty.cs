using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class ExchequerManaChangeProperty : EntityProperty
    {
        [field: SerializeField] public int Value { get; private set; }

        protected override void Add(GameEntity entity)
        {
            if (!entity.hasExchequerManaChangeRequest)
                entity.AddExchequerManaChangeRequest(Value);
        }

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasExchequerManaChangeRequest)
                entity.RemoveExchequerManaChangeRequest();
        }

        protected override void Replace(GameEntity entity)
        {
            if (entity.hasExchequerManaChangeRequest)
                entity.ReplaceExchequerManaChangeRequest(Value);
        }
    }
}