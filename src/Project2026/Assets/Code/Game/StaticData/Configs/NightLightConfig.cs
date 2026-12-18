using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    /// <summary>
    /// Night during a wave: how dark it gets and how the light map is drawn (see LightMapRenderSystem).
    /// What gives light is set per entity with LightSourceProperty / LightFlashProperty.
    /// </summary>
    [CreateAssetMenu(menuName = "Rendering/NightLightConfig")]
    public class NightLightConfig : ScriptableObject
    {
        [Tooltip("Color the unlit world is multiplied by at full night.")]
        [field: SerializeField] public Color AmbientColor { get; private set; } = new(0.2f, 0.24f, 0.42f, 1f);
        [Tooltip("Seconds of dusk and of dawn.")]
        [field: SerializeField] public float FadeDuration { get; private set; } = 2.5f;
        [Tooltip("Lit sprites never get brighter than this many times their day color.")]
        [field: SerializeField] public float MaxBrightness { get; private set; } = 1.25f;

        [Header("Light map")]
        [field: SerializeField] public Material LightMaterial { get; private set; }
        [Tooltip("Light map texels per world unit. Lights are soft, a low value is enough.")]
        [field: SerializeField] public float PixelsPerUnit { get; private set; } = 12f;
        [Tooltip("Longest side of the light map, pixels.")]
        [field: SerializeField] public int MaxTextureSize { get; private set; } = 1024;
        [Tooltip("World units the light map reaches past the level grid; farther out the world gets the ambient color.")]
        [field: SerializeField] public float Margin { get; private set; } = 8f;
        [Tooltip("Lights on top of the level unit budget (hit flashes, projectiles); extra ones are not drawn.")]
        [field: SerializeField] public int ExtraLights { get; private set; } = 256;
    }
}
