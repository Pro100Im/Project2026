using System;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    /// <summary>
    /// Animated main-menu backdrop (MenuBackdrop.shader). Positions and sizes are in art pixels (origin top-left, y down):
    /// 1376 x 768 of them, whatever the size of the picture. Defaults are the calm level: 1-2 px sway, slow drift.
    /// </summary>
    [Serializable]
    public class MenuBackdropSettings
    {
        public Shader Shader;
        [Tooltip("Drawn by Tools/MenuBackdrop/redraw.py.")]
        public Texture2D Background;
        [Tooltip("How many pixels of Background there are for one art pixel.")]
        [Range(1, 4)] public int PictureScale = 2;

        [Tooltip("One pixel for every art pixel. G water, B cloth, A clouds (R unused: trees stay still). Made by Tools/MenuBackdrop/make_mask.py.")]
        public Texture2D MotionMask;

        [Tooltip("Redraws per second. The motion is slow, 24 is plenty.")]
        [Range(10f, 60f)] public float Fps = 24f;

        [Tooltip("The line around leaves and smoke.")]
        public Color InkColor = new Color32(28, 35, 56, 255);

        [Header("Motion (amplitude px, speed)")]
        public Vector2 Water = new(1.4f, 2.2f);
        [Tooltip("Flags: x = how far they swing, y = drawn frames per second, like the flags of the crest.")]
        public Vector2 Cloth = new(2f, 8f);
        [Tooltip("Frames per wave cycle. Fewer than 8 reads as jitter instead of a wave.")]
        [Range(4, 16)] public int ClothFrames = 8;
        [Tooltip("Cloth wave number per pixel: higher = shorter ripples.")]
        public float ClothWave = 0.12f;
        public Vector2 Clouds = new(5f, 0.22f);

        [Header("River glints")]
        [Tooltip("Twinkles per glint cell per second.")]
        public float GlintRate = 0.12f;
        public float GlintStrength = 0.8f;
        [Tooltip("One glint spot per cell of this size.")]
        public float GlintCell = 11f;
        public Color GlintColor = Color.white;

        [Header("Falling leaves")]
        [Range(0, 16)] public int LeafCount = 10;
        public float LeafFallSpeed = 14f;
        public float LeafSway = 6f;
        public float LeafFallDistance = 70f;
        [Tooltip("Up to 4 areas (x0, y0, x1, y1) where leaves start falling.")]
        public Vector4[] LeafAreas =
        {
            new(20f, 380f, 240f, 520f),
            new(240f, 330f, 420f, 400f),
            new(620f, 530f, 900f, 600f),
            new(730f, 350f, 860f, 390f)
        };
        public Color LeafColorA = new Color32(124, 196, 85, 255);
        public Color LeafColorB = new Color32(204, 170, 72, 255);

        [Header("Chimney smoke")]
        public bool SmokeA = true;
        [Tooltip("The chimney opening painted by Tools/MenuBackdrop/add_chimney.py.")]
        public Vector2 SmokeAPoint = new(584f, 462f);
        public bool SmokeB;
        public Vector2 SmokeBPoint;
        public float SmokeRise = 7f;
        public float SmokeHeight = 45f;
        public float SmokePuffRadius = 7f;
        [Range(0f, 1f)] public float SmokeOpacity = 0.95f;
        public Color SmokeColor = new Color32(252, 247, 236, 255);
        [Tooltip("The side away from the light.")]
        public Color SmokeShade = new Color32(176, 175, 194, 255);

        [Header("Birds")]
        public bool Birds = true;
        [Tooltip("A flock crosses the sky once per this many seconds.")]
        public float BirdPeriod = 28f;
        public float BirdHeight = 140f;
        public float BirdSpeed = 60f;
        public Color BirdColor = new Color32(36, 42, 59, 255);
    }
}
