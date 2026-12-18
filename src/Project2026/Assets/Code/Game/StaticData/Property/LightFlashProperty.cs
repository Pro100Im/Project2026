using Code.Game.Features.NightLight;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Property
{
    /// <summary>
    /// A short flash of light that fades out (hit effects). LightFlashSystem removes the light when it is over.
    /// </summary>
    [Serializable]
    public class LightFlashProperty : EntityProperty
    {
        [field: SerializeField] public LightSourceShape Shape { get; private set; } = new()
        {
            Radius = 1.5f,
            Color = new Color(1f, 0.9f, 0.7f, 1f),
            Intensity = 1.5f,
        };

        [field: SerializeField] public float Duration { get; private set; } = 0.25f;

        protected override void Add(GameEntity entity)
        {
            entity.ReplaceLightSource(Shape);
            entity.ReplaceLightFlash(Duration, 0f);
        }

        protected override void Replace(GameEntity entity) => Add(entity);

        protected override void Remove(GameEntity entity)
        {
            if (entity.hasLightSource)
                entity.RemoveLightSource();

            if (entity.hasLightFlash)
                entity.RemoveLightFlash();
        }
    }
}
