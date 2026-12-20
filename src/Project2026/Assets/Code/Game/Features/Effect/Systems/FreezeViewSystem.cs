using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Effect.Systems
{
    /// <summary>
    /// Ice on a frozen unit: picks the frame of FreezeView from how long the freeze has lasted and how much is left.
    /// </summary>
    public class FreezeViewSystem : IExecuteSystem
    {
        private const float SizeStep = 0.6f;       // extra ice per cell of unit size above one

        private readonly IGroup<GameEntity> _effects;

        private readonly List<GameEntity> _buffer = new(64);

        public FreezeViewSystem()
        {
            _effects = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.FreezeView,
                    GameMatcher.FreezeDuration,
                    GameMatcher.Duration,
                    GameMatcher.TargetId,
                    GameMatcher.SpriteRenderer));
        }

        public void Execute()
        {
            var effects = _effects.GetEntities(_buffer);

            for (var i = 0; i < effects.Count; i++)
            {
                var effect = effects[i];
                var view = effect.freezeView;
                var left = effect.duration.Value;
                var elapsed = effect.freezeDuration.Value - left;

                Sprite frame;

                if (left < view.BreakTime && view.Break.Length > 0)
                    frame = Frame(view.Break, 1f - left / view.BreakTime);
                else if (elapsed < view.GrowTime && view.Grow.Length > 0)
                    frame = Frame(view.Grow, elapsed / view.GrowTime);
                else if (view.Hold.Length > 0)
                    frame = view.Hold[(int)((elapsed - view.GrowTime) * view.HoldFps) % view.Hold.Length];
                else
                    continue;

                var renderer = effect.spriteRenderer.Value;

                if (renderer.sprite == frame)
                    continue;

                renderer.sprite = frame;

                var scale = view.Scale * SizeFactor(effect.targetId.Value);
                renderer.transform.localScale = new Vector3(scale, scale, 1f);
            }
        }

        private static Sprite Frame(Sprite[] clip, float progress)
        {
            var index = (int)(Mathf.Clamp01(progress) * clip.Length);

            return clip[index < clip.Length ? index : clip.Length - 1];
        }

        private static float SizeFactor(int targetId)
        {
            var target = GetGameEntityById.Get(targetId);

            if (target == null || !target.hasUnitSize)
                return 1f;

            var size = target.unitSize.Value;
            var cells = size.x > size.y ? size.x : size.y;

            return 1f + SizeStep * (cells > 1 ? cells - 1 : 0);
        }
    }
}
