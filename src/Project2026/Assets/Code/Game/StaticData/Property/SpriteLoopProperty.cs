using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>
    /// Looping sprite animation of an entity with a SpriteRenderer (SpriteLoopSystem), e.g. the flame of a fire bolt.
    /// </summary>
    [Serializable]
    public class SpriteLoopProperty : EntityProperty
    {
        [field: SerializeField] public Sprite[] Frames { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public float Fps { get; private set; } = 12f;

        protected override void Add(GameEntity entity) => entity.ReplaceSpriteLoop(Frames, Fps);

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasSpriteLoop)
                entity.RemoveSpriteLoop();
        }
    }
}
