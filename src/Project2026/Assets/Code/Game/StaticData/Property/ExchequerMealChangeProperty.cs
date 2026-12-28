using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class ExchequerMealChangeProperty : EntityProperty
    {
        [field: SerializeField] public int Value { get; private set; }

        protected override void Add(GameEntity entity)
        {
            if (!entity.hasExchequerMealChangeRequest)
                entity.AddExchequerMealChangeRequest(Value);
        }

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasExchequerMealChangeRequest)
                entity.RemoveExchequerMealChangeRequest();
        }

        protected override void Replace(GameEntity entity)
        {
            if (entity.hasExchequerMealChangeRequest)
                entity.ReplaceExchequerMealChangeRequest(Value);
        }
    }
}