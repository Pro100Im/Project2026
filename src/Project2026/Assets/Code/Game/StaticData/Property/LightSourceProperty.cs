using Code.Game.Features.NightLight;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>
    /// The entity gives light at night (castle, towers, torches). Drawn by LightMapRenderSystem, no GameObject.
    /// </summary>
    [Serializable]
    public class LightSourceProperty : EntityProperty
    {
        [field: SerializeField] public LightSourceShape Shape { get; private set; } = new()
        {
            Radius = 3f,
            Color = new Color(1f, 0.85f, 0.6f, 1f),
            Intensity = 1f,
        };

        protected override void Add(GameEntity entity) => entity.ReplaceLightSource(Shape);

        // A tower upgrade may be the first config with a light.
        protected override void Replace(GameEntity entity) => entity.ReplaceLightSource(Shape);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasLightSource)
                entity.RemoveLightSource();
        }
    }
}
