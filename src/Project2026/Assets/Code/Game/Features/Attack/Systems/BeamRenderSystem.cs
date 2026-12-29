using Code.Game.Common.Entity;
using Code.Game.Common.Render;
using Code.Game.Features.Level;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Attack.Systems
{
    /// <summary>
    /// Draws every beam as one batched mesh (one draw call, no GameObjects): the body, a flash in the mouth and
    /// a flash on the target. The look is computed from the beam's age and hits in a row, nothing is stored.
    /// Atlas (see Tools/TowerAnim/generate_chaos_tower_anim.py): one row per beam style, from the bottom up (chaos, ice, light).
    /// The lower half of a row is the body, seamless along U (the texture repeats), the upper half holds two flash frames.
    /// </summary>
    public class BeamRenderSystem : IExecuteSystem, ITearDownSystem
    {
        private const int QuadsPerBeam = 3;
        private const int Styles = 3;
        private const float RowHeight = 1f / Styles;
        private const float HalfTexelU = 0.5f / 64f;
        private const float HalfTexelV = HalfTexelU / Styles;
        private const float BodyAspect = 2f;        // the body tile is twice as long as it is high
        private const float GrowTime = 0.06f;
        private const float FadeTime = 0.12f;
        private const float WobbleRate = 38f;
        private const float WobbleAmount = 0.12f;
        private const float FlashFps = 14f;
        private const float RayTail = 1.6f;         // the far end of a ray narrows to a point over this length

        private readonly BattleOverlayConfig _config;
        private readonly IGroup<GameEntity> _beams;
        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        private BatchedQuadMesh _mesh;

        public BeamRenderSystem(BattleOverlayConfig config)
        {
            _config = config;
            _beams = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Beam,
                    GameMatcher.OwnerId));
        }

        public void Execute()
        {
            if (!EnsureMesh())
                return;

            var beams = _beams.GetEntities(_buffer);

            _mesh.Begin();

            for (var i = 0; i < beams.Count; i++)
            {
                var entity = beams[i];

                if (entity.isDestructed)
                    continue;

                var tower = GetGameEntityById.Get(entity.ownerId.Value);

                if (tower == null || !tower.hasBeamAttack)
                    continue;

                if (!Draw(entity.beam, tower.beamAttack))
                    break; // full: drop the rest this frame
            }

            _mesh.End();
        }

        public void TearDown()
        {
            _mesh?.Dispose();
            _mesh = null;
        }

        private bool Draw(Beam beam, BeamAttack attack)
        {
            var age = beam.Age;
            var pop = Mathf.Clamp01(age / GrowTime) * Mathf.Clamp01((attack.Duration - age) / FadeTime);

            if (pop <= 0f)
                return true;

            if (attack.Pierce > 0f)
                return DrawRay(beam, attack);

            // The beam gets thicker the longer it stays on one target.
            var growth = Mathf.Clamp01(beam.HitsInRow * attack.TickInterval / Mathf.Max(0.01f, attack.Duration));
            var wobble = 1f + (Mathf.Sin(age * WobbleRate) * WobbleAmount);
            var half = attack.Width * 0.5f * Mathf.Lerp(0.75f, 1.25f, growth) * pop;
            var length = (beam.To - beam.From).magnitude;
            var tile = attack.Width * BodyAspect;
            var shift = Mathf.Repeat(age * _config.BeamFlowSpeed / tile, 1f);
            var white = new Color32(255, 255, 255, 255);

            var row = Mathf.Clamp(attack.Style, 0, Styles - 1) * RowHeight;
            var bodyUv = new Vector4(-shift, row + HalfTexelV, (length / tile) - shift, row + (0.5f * RowHeight) - HalfTexelV);

            if (!_mesh.TryAddLine(beam.From, beam.To, half * wobble, white, bodyUv))
                return false;

            var frame = (int)(age * FlashFps) & 1;
            var flash = half * 1.5f;

            return AddFlash(beam.From, flash * 0.8f, frame, row, white)
                && AddFlash(beam.To, flash * (2f - wobble), 1 - frame, row, white);
        }

        // A ray is at its widest at once and thins out to a thread; it has no flash at the end, everyone it hit shows one.
        private bool DrawRay(Beam beam, BeamAttack attack)
        {
            var left = 1f - Mathf.Clamp01(beam.Age / Mathf.Max(0.01f, attack.Duration));
            var half = attack.Width * 0.5f * left * Mathf.Sqrt(left) * (1f + (Mathf.Sin(beam.Age * WobbleRate) * WobbleAmount));

            if (half < 0.01f)
                return true;

            var line = beam.To - beam.From;
            var length = line.magnitude;

            if (length < 0.01f)
                return true;

            var tail = Mathf.Min(RayTail, length * 0.5f);
            var neck = beam.To - (line * (tail / length));
            var tile = attack.Width * BodyAspect;
            var shift = Mathf.Repeat(beam.Age * _config.BeamFlowSpeed / tile, 1f);
            var white = new Color32(255, 255, 255, 255);
            var row = Mathf.Clamp(attack.Style, 0, Styles - 1) * RowHeight;
            var low = row + HalfTexelV;
            var high = row + (0.5f * RowHeight) - HalfTexelV;
            var bend = ((length - tail) / tile) - shift;

            return _mesh.TryAddLine(beam.From, neck, half, white, new Vector4(-shift, low, bend, high))
                && _mesh.TryAddLine(neck, beam.To, half, white, new Vector4(bend, low, (length / tile) - shift, high), 0f)
                && AddFlash(beam.From, half * 1.6f, (int)(beam.Age * FlashFps) & 1, row, white);
        }

        private bool AddFlash(Vector2 center, float half, int frame, float row, Color32 color)
        {
            var uv = new Vector4(
                (frame * 0.5f) + HalfTexelU,
                row + (0.5f * RowHeight) + HalfTexelV,
                ((frame + 1) * 0.5f) - HalfTexelU,
                row + RowHeight - HalfTexelV);

            return _mesh.TryAdd(center.x - half, center.y - half, center.x + half, center.y + half, color, uv);
        }

        private bool EnsureMesh()
        {
            if (_mesh != null)
                return true;

            if (_config == null || _config.BeamMaterial == null)
                return false;

            _mesh = new BatchedQuadMesh(
                "TowerBeams",
                _config.BeamMaterial,
                _config.BeamSortingOrder,
                Mathf.Max(1, _config.MaxBeams) * QuadsPerBeam);

            return true;
        }
    }
}
