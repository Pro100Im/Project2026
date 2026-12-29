using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>A barrier on a cell: how long it stands and how it looks (BarrierMeltSystem, BarrierViewSystem).</summary>
    [Serializable]
    public class BarrierProperty : EntityProperty
    {
        [Tooltip("Seconds until it melts on its own.")]
        [field: SerializeField, Min(0.1f)] public float Lifetime { get; private set; } = 15f;

        [field: SerializeField] public Sprite[] Grow { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public Sprite Whole { get; private set; }
        [field: SerializeField] public Sprite Cracked { get; private set; }
        [field: SerializeField] public Sprite[] Break { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public float GrowTime { get; private set; } = 0.28f;
        [field: SerializeField] public float BreakTime { get; private set; } = 0.36f;

        protected override void Add(GameEntity entity)
        {
            entity.isBarrier = true;
            entity.ReplaceDuration(Lifetime);
            entity.ReplaceBarrierView(Grow, Whole, Cracked, Break, GrowTime, BreakTime, 0f, 0f);
        }

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            entity.isBarrier = false;

            if (entity.hasDuration)
                entity.RemoveDuration();

            if (entity.hasBarrierView)
                entity.RemoveBarrierView();
        }
    }
}
