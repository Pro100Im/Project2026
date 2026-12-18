using Entitas;
using System;
using UnityEngine;

namespace Code.Game.Features.NightLight
{
    /// <summary>On the game session: 0 is day, 1 is full night. Mutated in place by NightCycleSystem.</summary>
    [Game] public class NightAmount : IComponent { public float Value; }

    /// <summary>The entity lights the ground around it at night. No GameObject: LightMapRenderSystem draws it.</summary>
    [Game] public class LightSource : IComponent { public LightSourceShape Value; }

    /// <summary>The light of the entity fades out over Duration and is then removed (hit flashes). Age is mutated in place.</summary>
    [Game] public class LightFlash : IComponent { public float Duration; public float Age; }

    [Serializable]
    public struct LightSourceShape
    {
        [Tooltip("Reach of the light, world units.")]
        public float Radius;
        public Color Color;
        [Tooltip("Brightness at the center, 0..4. Above 1 the lit sprites get brighter than by day.")]
        public float Intensity;
        [Tooltip("Offset of the light from the entity position, world units.")]
        public Vector2 Offset;
        [Tooltip("How much the brightness wobbles, 0..1 (torches).")]
        public float FlickerAmount;
        [Tooltip("Wobbles per second.")]
        public float FlickerSpeed;
    }
}
