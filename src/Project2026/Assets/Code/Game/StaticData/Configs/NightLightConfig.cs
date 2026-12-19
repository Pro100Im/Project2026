using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    /// <summary>
    /// Night during a wave, dark as a fog of war: how dark it gets and how the light map is drawn (see LightMapRenderSystem).
    /// What gives light is set per entity with LightSourceProperty / LightFlashProperty.
    /// </summary>
    [CreateAssetMenu(menuName = "Rendering/NightLightConfig")]
    public class NightLightConfig : ScriptableObject
    {
        [Tooltip("Color the unlit world is multiplied by at full night.")]
        [field: SerializeField] public Color AmbientColor { get; private set; } = new(0.05f, 0.06f, 0.1f, 1f);
        [Tooltip("Seconds of dusk and of dawn.")]
        [field: SerializeField] public float FadeDuration { get; private set; } = 2.5f;
        [Tooltip("Lit sprites never get brighter than this many times their day color.")]
        [field: SerializeField] public float MaxBrightness { get; private set; } = 1f;
        [Tooltip("How far a light's soft tail reaches, in radii of its LightSource. The bright part stays about one radius wide.")]
        [field: SerializeField] public float LightSpread { get; private set; } = 1.5f;

        [Header("HP bars and damage numbers")]
        [Tooltip("Where the light is darker than this, bars and numbers are hidden (fog of war).")]
        [field: SerializeField] public float OverlayHideBelow { get; private set; } = 0.12f;
        [Tooltip("Where the light is at least this bright, bars and numbers are fully visible.")]
        [field: SerializeField] public float OverlayFullAt { get; private set; } = 0.45f;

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
