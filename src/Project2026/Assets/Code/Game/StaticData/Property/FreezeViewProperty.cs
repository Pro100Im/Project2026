using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>
    /// Ice on a frozen unit, driven by the freeze duration (FreezeViewSystem): Grow plays over GrowTime when the
    /// freeze starts, Break over the last BreakTime, Hold loops in between.
    /// </summary>
    [Serializable]
    public class FreezeViewProperty : EntityProperty
    {
        [field: SerializeField] public Sprite[] Grow { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public Sprite[] Hold { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public Sprite[] Break { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public float GrowTime { get; private set; } = 0.28f;
        [field: SerializeField] public float BreakTime { get; private set; } = 0.36f;
        [field: SerializeField] public float HoldFps { get; private set; } = 8f;

        [Tooltip("Size of the ice on a unit of one cell; larger units get proportionally more.")]
        [field: SerializeField] public float Scale { get; private set; } = 1.2f;

        protected override void Add(GameEntity entity) =>
            entity.ReplaceFreezeView(Grow, Hold, Break, GrowTime, BreakTime, HoldFps, Scale);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasFreezeView)
                entity.RemoveFreezeView();
        }
    }
}
