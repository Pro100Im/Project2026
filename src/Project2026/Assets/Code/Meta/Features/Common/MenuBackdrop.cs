using Code.Game.StaticData.Configs;
using UnityEngine;
using UnityEngine.UIElements;

namespace Code.Meta.UI.Common
{
    /// <summary>
    /// Animated main-menu background: MenuBackdrop.shader moves the art by a motion mask (river, flags, clouds),
    /// then draws leaves, smoke and birds on top, into one RenderTexture shown like the static picture
    /// (scale-and-crop). Passive: everything is a function of time, no game logic, no per-frame allocation.
    /// Without a shader or textures it draws nothing and the parent's static background stays visible.
    /// </summary>
    public sealed class MenuBackdrop : VisualElement
    {
        private const long TickMs = 16;
        private const int MaxLeafAreas = 4;

        // Passes of the shader, and the quads of the second one: the smoke of two chimneys, leaves, birds.
        private const int PicturePass = 0;
        private const int DetailsPass = 1;
        private const int DetailVertices = (2 + 16 + 4) * 6;

        private static readonly int ArtSizeId = Shader.PropertyToID("_ArtSize");
        private static readonly int TimeId = Shader.PropertyToID("_BackTime");
        private static readonly int MotionMaskId = Shader.PropertyToID("_MotionMask");
        private static readonly int WaterId = Shader.PropertyToID("_Water");
        private static readonly int ClothId = Shader.PropertyToID("_Cloth");
        private static readonly int CloudId = Shader.PropertyToID("_Cloud");
        private static readonly int GlintsId = Shader.PropertyToID("_Glints");
        private static readonly int GlintColorId = Shader.PropertyToID("_GlintColor");
        private static readonly int InkId = Shader.PropertyToID("_Ink");
        private static readonly int LeavesId = Shader.PropertyToID("_Leaves");
        private static readonly int LeafAreasId = Shader.PropertyToID("_LeafAreas");
        private static readonly int LeafColorAId = Shader.PropertyToID("_LeafColorA");
        private static readonly int LeafColorBId = Shader.PropertyToID("_LeafColorB");
        private static readonly int SmokeAId = Shader.PropertyToID("_SmokeA");
        private static readonly int SmokeBId = Shader.PropertyToID("_SmokeB");
        private static readonly int SmokeId = Shader.PropertyToID("_Smoke");
        private static readonly int SmokeColorId = Shader.PropertyToID("_SmokeColor");
        private static readonly int SmokeShadeId = Shader.PropertyToID("_SmokeShade");
        private static readonly int BirdsId = Shader.PropertyToID("_Birds");
        private static readonly int BirdColorId = Shader.PropertyToID("_BirdColor");

        private readonly Vector4[] _leafAreas = new Vector4[MaxLeafAreas];
        private readonly IVisualElementScheduledItem _tick;

        private MenuBackdropSettings _settings;
        private Material _material;
        private RenderTexture _target;
        private float _lastDraw = -1f;

        public MenuBackdrop()
        {
            pickingMode = PickingMode.Ignore;
            // Fills its parent and frames the art like -unity-background-scale-mode: scale-and-crop.
            style.position = Position.Absolute;
            style.left = 0f;
            style.top = 0f;
            style.right = 0f;
            style.bottom = 0f;
            style.backgroundSize = new BackgroundSize(BackgroundSizeType.Cover);
            style.backgroundPositionX = new BackgroundPosition(BackgroundPositionKeyword.Center);
            style.backgroundPositionY = new BackgroundPosition(BackgroundPositionKeyword.Center);

            _tick = schedule.Execute(Tick).Every(TickMs);
            _tick.Pause();
        }

        public void SetSettings(MenuBackdropSettings settings)
        {
            _settings = settings;

            var ready = settings != null && settings.Shader != null && settings.Background != null && settings.MotionMask != null;

            if (!ready)
            {
                style.display = DisplayStyle.None;
                return;
            }

            if (_material == null || _material.shader != settings.Shader)
            {
                DestroyMaterial();
                _material = new Material(settings.Shader) { hideFlags = HideFlags.HideAndDontSave };
            }

            var background = settings.Background;

            if (_target == null || _target.width != background.width || _target.height != background.height)
            {
                ReleaseTarget();
                _target = new RenderTexture(background.width, background.height, 0, RenderTextureFormat.ARGB32)
                {
                    filterMode = background.filterMode,
                    wrapMode = TextureWrapMode.Clamp,
                    hideFlags = HideFlags.HideAndDontSave
                };
                _target.Create();
            }

            style.display = DisplayStyle.Flex;
            Draw();
            style.backgroundImage = Background.FromRenderTexture(_target);
        }

        public void SetRunning(bool running)
        {
            if (running)
                _tick.Resume();
            else
                _tick.Pause();
        }

        public void Dispose()
        {
            _tick.Pause();
            style.backgroundImage = new StyleBackground();
            ReleaseTarget();
            DestroyMaterial();
        }

        private void Tick(TimerState timer)
        {
            // Hidden (display none / invisible / detached): no GPU work at all.
            if (_material == null || panel == null || !visible || resolvedStyle.display == DisplayStyle.None)
                return;

            if (Time.unscaledTime - _lastDraw >= 1f / Mathf.Max(1f, _settings.Fps))
            {
                Draw();
                MarkDirtyRepaint();
            }
        }

        private void Draw()
        {
            _lastDraw = Time.unscaledTime;

            // Wrapped so the sine phases keep their float precision in long sessions.
            Draw(_lastDraw % 3600f);
        }

        private void Draw(float time)
        {
            // Set every frame so the settings can be tuned live in the inspector.
            ApplySettings();
            _material.SetFloat(TimeId, time);

            var active = RenderTexture.active;
            Graphics.Blit(_settings.Background, _target, _material, PicturePass);
            Graphics.SetRenderTarget(_target);
            _material.SetPass(DetailsPass);
            Graphics.DrawProceduralNow(MeshTopology.Triangles, DetailVertices);
            RenderTexture.active = active;
        }

        private void ApplySettings()
        {
            var s = _settings;
            var m = _material;
            var scale = Mathf.Max(1, s.PictureScale);

            m.SetTexture(MotionMaskId, s.MotionMask);
            m.SetVector(ArtSizeId, new Vector4((float)s.Background.width / scale, (float)s.Background.height / scale, scale, 0f));
            m.SetColor(InkId, s.InkColor);
            m.SetVector(WaterId, s.Water);
            m.SetVector(ClothId, new Vector4(s.Cloth.x, s.Cloth.y, s.ClothWave, s.ClothFrames));
            m.SetVector(CloudId, s.Clouds);
            m.SetVector(GlintsId, new Vector4(s.GlintRate, s.GlintStrength, s.GlintCell, 0f));
            m.SetColor(GlintColorId, s.GlintColor);

            var areas = s.LeafAreas;
            var areaCount = areas != null ? Mathf.Min(areas.Length, MaxLeafAreas) : 0;

            for (var i = 0; i < MaxLeafAreas; i++)
                _leafAreas[i] = areaCount > 0 ? areas[i % areaCount] : Vector4.zero;

            m.SetVector(LeavesId, new Vector4(areaCount > 0 ? s.LeafCount : 0, s.LeafFallSpeed, s.LeafSway, s.LeafFallDistance));
            m.SetVectorArray(LeafAreasId, _leafAreas);
            m.SetColor(LeafColorAId, s.LeafColorA);
            m.SetColor(LeafColorBId, s.LeafColorB);

            m.SetVector(SmokeAId, new Vector4(s.SmokeAPoint.x, s.SmokeAPoint.y, s.SmokeA ? 1f : 0f, 0f));
            m.SetVector(SmokeBId, new Vector4(s.SmokeBPoint.x, s.SmokeBPoint.y, s.SmokeB ? 1f : 0f, 0f));
            m.SetVector(SmokeId, new Vector4(s.SmokeRise, s.SmokeHeight, s.SmokePuffRadius, s.SmokeOpacity));
            m.SetColor(SmokeColorId, s.SmokeColor);
            m.SetColor(SmokeShadeId, s.SmokeShade);

            m.SetVector(BirdsId, new Vector4(s.BirdPeriod, s.BirdHeight, s.BirdSpeed, s.Birds ? 1f : 0f));
            m.SetColor(BirdColorId, s.BirdColor);
        }

        private void ReleaseTarget()
        {
            if (_target == null)
                return;

            _target.Release();
            Object.Destroy(_target);
            _target = null;
        }

        private void DestroyMaterial()
        {
            if (_material == null)
                return;

            Object.Destroy(_material);
            _material = null;
        }
    }
}
