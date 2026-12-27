using Code.Game.Common.Render;
using Code.Game.Common.Time;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Ability.Systems
{
    /// <summary>
    /// Draws the jumps of chain lightning as one batched mesh (one draw call, no GameObjects) and removes them when they
    /// have faded. Atlas (see Tools/Ability/generate_chain_lightning.py): one shape of the bolt per row, seamless along U.
    /// </summary>
    public class ChainArcRenderSystem : IExecuteSystem, ITearDownSystem
    {
        private const int Shapes = 4;
        private const float HalfTexelV = 0.5f / 256f;
        private const float BodyAspect = 2f;    // the tile is twice as long as it is high
        private const float Duration = 0.3f;
        private const float HoldTime = 0.14f;   // at full width, then it gets thinner
        private const float ShapeFps = 16f;
        private const float Golden = 0.618034f;

        private readonly BattleOverlayConfig _config;
        private readonly ITimeService _timeService;
        private readonly IGroup<GameEntity> _arcs;
        private readonly List<GameEntity> _buffer = new(32);

        private BatchedQuadMesh _mesh;

        public ChainArcRenderSystem(BattleOverlayConfig config, ITimeService timeService)
        {
            _config = config;
            _timeService = timeService;
            _arcs = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(GameMatcher.ChainArc)
                .NoneOf(GameMatcher.Destructed));
        }

        public void Execute()
        {
            var drawn = EnsureMesh();
            var arcs = _arcs.GetEntities(_buffer);

            if (drawn)
                _mesh.Begin();

            for (var i = 0; i < arcs.Count; i++)
            {
                var arc = arcs[i].chainArc;

                if (arc.Age >= Duration)
                {
                    arcs[i].isDestructed = true;
                    continue;
                }

                if (drawn)
                    Draw(arc);

                arc.Age += _timeService.DeltaTime;
            }

            if (drawn)
                _mesh.End();
        }

        public void TearDown()
        {
            _mesh?.Dispose();
            _mesh = null;
        }

        // Past the capacity of the mesh arcs are simply not drawn.
        private void Draw(ChainArc arc)
        {
            var width = _config.ChainArcWidth;
            var thin = 1f - Mathf.Clamp01((arc.Age - HoldTime) / (Duration - HoldTime));
            var step = (int)(arc.Age * ShapeFps);
            var row = (step + (arc.Seed & 3)) % Shapes;
            var start = Mathf.Repeat((arc.Seed + step) * Golden, 1f);
            var length = (arc.To - arc.From).magnitude / (width * BodyAspect);

            var uv = new Vector4(
                start,
                ((float)row / Shapes) + HalfTexelV,
                start + length,
                ((row + 1f) / Shapes) - HalfTexelV);

            _mesh.TryAddLine(arc.From, arc.To, width * 0.5f * thin, new Color32(255, 255, 255, 255), uv);
        }

        private bool EnsureMesh()
        {
            if (_mesh != null)
                return true;

            if (_config == null || _config.ChainArcMaterial == null)
                return false;

            _mesh = new BatchedQuadMesh(
                "ChainLightning",
                _config.ChainArcMaterial,
                _config.ChainArcSortingOrder,
                Mathf.Max(1, _config.MaxChainArcs));

            return true;
        }
    }
}
