using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>
    /// Sprite animation played once from the moment the entity appears (SpriteOnceSystem); it stays on the last frame.
    /// For one-shot effects, e.g. the burst of a spell.
    /// </summary>
    [Serializable]
    public class SpriteOnceProperty : EntityProperty
    {
        [field: SerializeField] public Sprite[] Frames { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public float Fps { get; private set; } = 12f;

        protected override void Add(GameEntity entity) => entity.ReplaceSpriteOnce(Frames, Fps, 0f);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasSpriteOnce)
                entity.RemoveSpriteOnce();
        }
    }
}
