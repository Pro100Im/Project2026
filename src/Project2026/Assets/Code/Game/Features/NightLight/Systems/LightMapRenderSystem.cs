using Code.Game.Common.Render;
using Code.Game.Features.Level;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.NightLight.Systems
{
    /// <summary>
    /// Night lighting without Light2D. Every LightSource is one quad in a batched mesh; the mesh is drawn
    /// additively over the ambient color into one texture that covers the whole level in world space (a single
    /// draw call for all lights). The shared sprite shader multiplies its color by that texture; the overlay
    /// shaders (HP bars, damage numbers) fade out where it is dark, so the night hides what is not lit.
    /// The texture and the mesh are created once per level; a frame allocates nothing.
    /// By day nothing is drawn and the sprite shader skips the light (_NightLightOn = 0).
    /// </summary>
    public class LightMapRenderSystem : IExecuteSystem, ITearDownSystem
    {
        // Alpha of a light vertex carries the intensity as 0..MaxIntensity (see LightBlob.shader).
        private const float MaxIntensity = 4f;

        private static readonly int LightTexId = Shader.PropertyToID("_NightLightTex");
        private static readonly int LightRectId = Shader.PropertyToID("_NightLightRect");
        private static readonly int LightOnId = Shader.PropertyToID("_NightLightOn");
        private static readonly int LightMaxId = Shader.PropertyToID("_NightLightMax");
        private static readonly int OverlayMinId = Shader.PropertyToID("_NightOverlayMin");
        private static readonly int OverlayFullId = Shader.PropertyToID("_NightOverlayFull");

        private static readonly Vector4 FullUv = new(0f, 0f, 1f, 1f);

        private readonly NightLightConfig _config;
        private readonly IGroup<GameEntity> _maps;
        private readonly IGroup<GameEntity> _sessions;
        private readonly IGroup<GameEntity> _lights;
        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        private BatchedQuadMesh _mesh;
        private RenderTexture _texture;
        private Vector4 _rect;
        private bool _lit;

        public LightMapRenderSystem(NightLightConfig config)
        {
            _config = config;

            var game = Contexts.sharedInstance.game;
            _maps = game.GetGroup(GameMatcher.Arena);
            _sessions = game.GetGroup(GameMatcher.GameSession);
            _lights = game.GetGroup(GameMatcher.LightSource);
        }

        public void Execute()
        {
            var map = _maps.GetSingleEntity();
            var session = _sessions.GetSingleEntity();

            if (map == null || session == null || _config == null || _config.LightMaterial == null)
                return;

            // A normal pause keeps the last light map (lights and flicker freeze); after the battle the fade
            // to day is still drawn.
            if (session.isPause && !session.isForcedPause && _lit)
                return;

            var night = session.hasNightAmount ? session.nightAmount.Value : 0f;

            if (night <= 0f)
            {
                SetLit(false);
                return;
            }

            var arena = map.arena.Value;

            EnsureTargets(arena);
            FillLights(arena, night);
            Draw(night);
            SetLit(true);
        }

        public void TearDown()
        {
            SetLit(false);
            Shader.SetGlobalTexture(LightTexId, Texture2D.whiteTexture);

            _mesh?.Dispose();
            _mesh = null;

            if (_texture != null)
            {
                _texture.Release();
                Object.Destroy(_texture);
                _texture = null;
            }
        }

        private void SetLit(bool lit)
        {
            if (_lit == lit)
                return;

            _lit = lit;
            Shader.SetGlobalFloat(LightOnId, lit ? 1f : 0f);
        }

        private void EnsureTargets(LevelArena arena)
        {
            var capacity = arena.MaxItems + Mathf.Max(0, _config.ExtraLights);

            if (_mesh == null)
                _mesh = new BatchedQuadMesh("NightLights", _config.LightMaterial, 0, capacity, false);
            else
                _mesh.EnsureCapacity(capacity);

            if (_texture != null)
                return;

            var margin = Mathf.Max(0f, _config.Margin);
            var width = (arena.Width * arena.CellSize) + (margin * 2f);
            var height = (arena.Height * arena.CellSize) + (margin * 2f);
            var maxSize = Mathf.Max(16, _config.MaxTextureSize);
            var pixelsPerUnit = Mathf.Min(_config.PixelsPerUnit, maxSize / Mathf.Max(width, height));

            var format = SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.ARGBHalf)
                ? RenderTextureFormat.ARGBHalf
                : RenderTextureFormat.Default;

            _texture = new RenderTexture(
                Mathf.Max(1, Mathf.CeilToInt(width * pixelsPerUnit)),
                Mathf.Max(1, Mathf.CeilToInt(height * pixelsPerUnit)),
                0, format, RenderTextureReadWrite.Linear)
            {
                name = "NightLightMap",
                hideFlags = HideFlags.DontSave,
                filterMode = FilterMode.Bilinear,
                wrapMode = TextureWrapMode.Clamp,
                useMipMap = false,
                autoGenerateMips = false,
            };
            _texture.Create();

            _rect = new Vector4(arena.WorldMin.x - margin, arena.WorldMin.y - margin, 1f / width, 1f / height);
        }

        private void FillLights(LevelArena arena, float night)
        {
            var lights = _lights.GetEntities(LevelBuffers.Fit(_buffer, arena));
            var time = Time.time;

            // The quad is wider than the radius: the falloff has a long dim tail (see LightBlob.shader).
            var spread = Mathf.Max(1f, _config.LightSpread);

            _mesh.Begin();

            for (var i = 0; i < lights.Count; i++)
            {
                var entity = lights[i];

                if (entity.isDestructed || entity.isDead || !TryGetPosition(entity, out var position))
                    continue;

                var shape = entity.lightSource.Value;
                var intensity = shape.Intensity * night;

                if (shape.FlickerAmount > 0f)
                {
                    // Two sines out of step, shifted per entity: torches do not pulse in unison.
                    var phase = (time * shape.FlickerSpeed * 6.2831853f) + ((entity.hasId ? entity.id.Value : 0) * 1.618f);
                    var wobble = (Mathf.Sin(phase) * 0.6f) + (Mathf.Sin((phase * 2.37f) + 1.3f) * 0.4f);

                    intensity *= 1f - (shape.FlickerAmount * (0.5f + (0.5f * wobble)));
                }

                if (entity.hasLightFlash)
                {
                    var flash = entity.lightFlash;
                    var left = flash.Duration > 0f ? 1f - Mathf.Clamp01(flash.Age / flash.Duration) : 0f;

                    intensity *= left * left;
                }

                if (intensity <= 0f || shape.Radius <= 0f)
                    continue;

                Color32 color = shape.Color;
                color.a = (byte)Mathf.Clamp(Mathf.RoundToInt(intensity / MaxIntensity * 255f), 0, 255);

                var x = position.x + shape.Offset.x;
                var y = position.y + shape.Offset.y;

                var reach = shape.Radius * spread;

                if (!_mesh.TryAdd(x - reach, y - reach, x + reach, y + reach, color, FullUv))
                {
                    arena.NoteOverflow();
                    break;
                }
            }

            _mesh.End();
        }

        private void Draw(float night)
        {
            var ambient = Color.Lerp(Color.white, _config.AmbientColor, night);

            if (QualitySettings.activeColorSpace == ColorSpace.Linear)
                ambient = ambient.linear;

            // Globals first: SetPass captures them for the light pass.
            Shader.SetGlobalVector(LightRectId, _rect);
            Shader.SetGlobalFloat(LightMaxId, Mathf.Max(1f, _config.MaxBrightness));
            Shader.SetGlobalFloat(OverlayMinId, _config.OverlayHideBelow);
            Shader.SetGlobalFloat(OverlayFullId, _config.OverlayFullAt);
            Shader.SetGlobalTexture(LightTexId, _texture);

            var previous = RenderTexture.active;

            Graphics.SetRenderTarget(_texture);
            GL.Clear(false, true, ambient);

            if (_mesh.Count > 0 && _config.LightMaterial.SetPass(0))
                Graphics.DrawMeshNow(_mesh.Mesh, Matrix4x4.identity);

            RenderTexture.active = previous;
        }

        /// <summary>The drawn position: the view when there is one, else the simulated or the spawn position.</summary>
        private static bool TryGetPosition(GameEntity entity, out Vector3 position)
        {
            if (entity.hasTransform && entity.transform.Value != null)
                position = entity.transform.Value.position;
            else if (entity.hasWoldPos)
                position = entity.woldPos.Value;
            else if (entity.hasSpawnPosition)
                position = entity.spawnPosition.Value;
            else
            {
                position = default;
                return false;
            }

            return true;
        }
    }
}
