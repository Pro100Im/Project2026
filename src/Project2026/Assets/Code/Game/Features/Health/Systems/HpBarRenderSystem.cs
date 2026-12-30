using Code.Game.Common.Entity;
using Code.Game.Common.Render;
using Code.Game.Features.Level;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Health.Systems
{
    /// <summary>
    /// Draws every HP bar as 3 rounded quads (frame, back fill, front fill) into one batched mesh: all bars are a single
    /// draw call, no GameObject per bar. Runs after InterpolateUnitViewSystem, so a bar sticks to the drawn
    /// (interpolated) unit position. The mesh is sized once per level from the level budget.
    /// Every vertex of a bar carries the position of its unit in the uv: at night the shader shows or hides the
    /// whole bar by the light at that point. The shader draws each quad as a pill, and the fills with the light top
    /// stripe of the HUD wave bar (see OverlayColor.shader).
    /// </summary>
    public class HpBarRenderSystem : IExecuteSystem, ITearDownSystem
    {
        private const int QuadsPerBar = 3;

        private readonly BattleOverlayConfig _config;
        private readonly IGroup<GameEntity> _maps;
        private readonly IGroup<GameEntity> _hpBars;
        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        private BatchedQuadMesh _mesh;
        private Color32 _frontColor;
        private Color32 _backFillColor;
        private Color32 _backColor;

        public HpBarRenderSystem(BattleOverlayConfig config)
        {
            _config = config;

            var game = Contexts.sharedInstance.game;
            _maps = game.GetGroup(GameMatcher.Arena);
            _hpBars = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.HpBar,
                    GameMatcher.HpBarFill,
                    GameMatcher.TargetId));
        }

        public void Execute()
        {
            var map = _maps.GetSingleEntity();

            if (map == null || _config == null || _config.HpBarMaterial == null)
                return;

            var arena = map.arena.Value;

            EnsureMesh(arena.MaxItems * QuadsPerBar);

            var hpBars = _hpBars.GetEntities(LevelBuffers.Fit(_buffer, arena));

            _mesh.Begin();

            for (var i = 0; i < hpBars.Count; i++)
            {
                var bar = hpBars[i];

                if (bar.isDestructed || !TryGetPosition(bar, out var position, out var owner))
                    continue;

                var shape = bar.hpBar.Value;
                var fill = bar.hpBarFill.Value;

                var halfWidth = shape.Width * 0.5f;
                var halfHeight = shape.Height * 0.5f;
                var left = position.x - halfWidth;
                var bottom = position.y - halfHeight;
                var top = position.y + halfHeight;
                var lightPoint = new Vector4(owner.x, owner.y, owner.x, owner.y);

                _mesh.TryAdd(
                    left - shape.Border, bottom - shape.Border,
                    position.x + halfWidth + shape.Border, top + shape.Border,
                    _backColor, lightPoint);

                if (fill.BackFill > 0f)
                    _mesh.TryAdd(left, bottom, left + (shape.Width * Mathf.Clamp01(fill.BackFill)), top, _backFillColor, lightPoint, shaded: true);

                if (fill.Fill > 0f)
                    _mesh.TryAdd(left, bottom, left + (shape.Width * Mathf.Clamp01(fill.Fill)), top, _frontColor, lightPoint, shaded: true);
            }

            _mesh.End();
        }

        public void TearDown()
        {
            _mesh?.Dispose();
            _mesh = null;
        }

        private void EnsureMesh(int quads)
        {
            if (_mesh == null)
            {
                _frontColor = _config.HpBarFrontColor;
                _backFillColor = _config.HpBarBackFillColor;
                _backColor = _config.HpBarBackColor;
                _mesh = new BatchedQuadMesh("HpBars", _config.HpBarMaterial, _config.HpBarSortingOrder, quads, withShape: true);
                return;
            }

            _mesh.EnsureCapacity(quads);
        }

        /// <summary>
        /// Same placement rules as AttachPosToTargetSystem used for the old bar GameObjects.
        /// <paramref name="owner"/> is where the unit itself is drawn (the bar without its offset).
        /// </summary>
        private static bool TryGetPosition(GameEntity bar, out Vector3 position, out Vector3 owner)
        {
            var target = GetGameEntityById.Get(bar.targetId.Value);

            // Whole crystals of a wall stand shoulder to shoulder: their bars would cover them, so a bar shows after the first hit.
            if (target == null || (target.isBarrier && target.currentHealth.Value >= target.maxHealth.Value))
            {
                position = default;
                owner = default;
                return false;
            }

            var offset = bar.hasMovementOffset ? bar.movementOffset.Value : Vector3.zero;

            // Over a pig that was a troll the bar comes down to the pig.
            if (target.hasPolymorphOrigin)
                offset.y = target.polymorphOrigin.HpBarHeight;

            if (target.hasSimSlot && target.hasTransform)
            {
                owner = target.transform.Value.position;
                position = owner + offset;
            }
            else if (target.isMoving && target.hasWoldPos)
            {
                owner = target.woldPos.Value;
                position = owner + offset;
            }
            else if (bar.hasSpawnPosition)
            {
                position = bar.spawnPosition.Value;
                owner = target.hasWoldPos ? target.woldPos.Value : position;
            }
            else
            {
                owner = target.hasWoldPos ? target.woldPos.Value : Vector3.zero;
                position = owner + offset;
            }

            return true;
        }
    }
}
