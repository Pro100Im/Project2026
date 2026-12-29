using TMPro;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    /// <summary>
    /// Look of the batched battle overlays: HP bars, damage numbers, reward coins, meat and mana potions. Each overlay is one mesh, one draw call
    /// (see BatchedQuadMesh), instead of a GameObject per bar / per number.
    /// </summary>
    [CreateAssetMenu(menuName = "Rendering/BattleOverlayConfig")]
    public class BattleOverlayConfig : ScriptableObject
    {
        [Header("HP bars")]
        [field: SerializeField] public Material HpBarMaterial { get; private set; }
        [field: SerializeField] public int HpBarSortingOrder { get; private set; } = 9;
        [field: SerializeField] public Color HpBarFrontColor { get; private set; } = new(0.996f, 0.239f, 0.239f, 1f);
        [field: SerializeField] public Color HpBarBackFillColor { get; private set; } = new(1f, 0.922f, 0.804f, 1f);
        [field: SerializeField] public Color HpBarBackColor { get; private set; } = new(0.226f, 0.146f, 0.11f, 1f);

        [Header("Damage numbers")]
        [field: SerializeField] public Material DigitsMaterial { get; private set; }
        [field: SerializeField] public TMP_FontAsset Font { get; private set; }
        [field: SerializeField] public int TextSortingOrder { get; private set; } = 50;
        [Tooltip("Same meaning as TextMeshPro (3D) font size.")]
        [field: SerializeField] public float FontSize { get; private set; } = 5f;
        [field: SerializeField] public float Duration { get; private set; } = 1.4f;
        [field: SerializeField] public float FloatDistance { get; private set; } = 1f;
        [Tooltip("At most this many numbers on screen; extra ones are not drawn.")]
        [field: SerializeField] public int MaxTexts { get; private set; } = 256;
        [Tooltip("SDF padding around a glyph quad, atlas pixels (covers the outline).")]
        [field: SerializeField] public float GlyphPadding { get; private set; } = 5f;

        [Header("Coin, meat and mana burst (kill reward)")]
        [Tooltip("OverlaySprite material with the coin sheet made by Tools/Rewards/generate_coin.py.")]
        [field: SerializeField] public Material CoinMaterial { get; private set; }
        [field: SerializeField] public int CoinSortingOrder { get; private set; } = 8;
        [Tooltip("World size of one sheet cell (20 px: the coin itself is 13 px of it).")]
        [field: SerializeField] public float CoinSize { get; private set; } = 0.26f;
        [Tooltip("World size of one sheet cell of a piece of meat.")]
        [field: SerializeField] public float MealSize { get; private set; } = 0.36f;
        [Tooltip("World size of one sheet cell of a mana potion.")]
        [field: SerializeField] public float ManaSize { get; private set; } = 0.36f;
        [field: SerializeField] public int CoinAtlasColumns { get; private set; } = 23;
        [Tooltip("Seconds from the kill until the coins are gone; they fade over the last quarter second.")]
        [field: SerializeField] public float CoinDuration { get; private set; } = 1.25f;
        [field: SerializeField] public float CoinGravity { get; private set; } = 16f;
        [Tooltip("Upward speed of a coin when it pops out: min, max.")]
        [field: SerializeField] public Vector2 CoinJumpSpeed { get; private set; } = new(3.2f, 4.6f);
        [Tooltip("Sideways speed of the outermost coins.")]
        [field: SerializeField] public float CoinSpreadSpeed { get; private set; } = 1.1f;
        [Tooltip("Part of the speed a coin keeps when it bounces.")]
        [field: SerializeField] public float CoinBounce { get; private set; } = 0.45f;
        [Tooltip("At most this many bursts on screen; extra ones are not drawn.")]
        [field: SerializeField] public int MaxCoinBursts { get; private set; } = 64;
        [Tooltip("Coins, meat and mana potions together.")]
        [field: SerializeField] public int MaxCoinsPerBurst { get; private set; } = 6;

        [Header("Tower beams")]
        [Tooltip("OverlaySprite material with chaos_beam.png (Tools/TowerAnim/generate_chaos_tower_anim.py).")]
        [field: SerializeField] public Material BeamMaterial { get; private set; }
        [field: SerializeField] public int BeamSortingOrder { get; private set; } = 8;
        [Tooltip("How fast the fire runs along the beam, world units per second.")]
        [field: SerializeField] public float BeamFlowSpeed { get; private set; } = 5f;
        [Tooltip("At most this many beams on screen; extra ones are not drawn.")]
        [field: SerializeField] public int MaxBeams { get; private set; } = 64;

        [Header("Chain lightning")]
        [Tooltip("OverlaySprite material with ChainLightningArc.png (Tools/Ability/generate_chain_lightning.py).")]
        [field: SerializeField] public Material ChainArcMaterial { get; private set; }
        [field: SerializeField] public int ChainArcSortingOrder { get; private set; } = 18999;
        [Tooltip("Height of the arc texture row in world units; the bolt itself takes about half of it.")]
        [field: SerializeField] public float ChainArcWidth { get; private set; } = 0.64f;
        [Tooltip("At most this many jumps on screen; extra ones are not drawn.")]
        [field: SerializeField] public int MaxChainArcs { get; private set; } = 64;
    }
}
