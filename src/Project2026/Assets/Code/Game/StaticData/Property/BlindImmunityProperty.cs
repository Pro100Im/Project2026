using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    [Serializable]
    public class BlindImmunityProperty : EntityProperty
    {
        [Tooltip("Seconds after the blindness when the unit cannot be blinded again.")]
        [field: SerializeField] public float Duration { get; private set; }

        protected override void Add(GameEntity entity)
        {
            if (!entity.hasBlindImmunity)
                entity.AddBlindImmunity(Duration);
        }

        protected override void Replace(GameEntity entity)
        {
            if (entity.hasBlindImmunity)
                entity.ReplaceBlindImmunity(Duration);
        }

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasBlindImmunity)
                entity.RemoveBlindImmunity();
        }
    }
}
