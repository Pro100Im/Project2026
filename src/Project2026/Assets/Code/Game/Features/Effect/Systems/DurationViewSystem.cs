using Code.Game.Common.Entity;
using Code.Game.Common.Time;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Effect.Systems
{
    /// <summary>
    /// Sprite of a timed effect on a unit (ice of the freeze, frost of the chill): picks the frame of DurationView
    /// from how long the effect has been shown and how much of its Duration is left.
    /// </summary>
    public class DurationViewSystem : IExecuteSystem
    {
        private const float SizeStep = 0.6f;       // extra size per cell of unit size above one

        private readonly ITimeService _timeService;

        private readonly IGroup<GameEntity> _effects;

        private readonly List<GameEntity> _buffer = new(64);

        public DurationViewSystem(ITimeService timeService)
        {
            _timeService = timeService;

            _effects = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.DurationView,
                    GameMatcher.Duration,
                    GameMatcher.TargetId,
                    GameMatcher.SpriteRenderer));
        }

        public void Execute()
        {
            var effects = _effects.GetEntities(_buffer);
            var deltaTime = _timeService.DeltaTime;

            for (var i = 0; i < effects.Count; i++)
            {
                var effect = effects[i];
                var view = effect.durationView;
                var left = effect.duration.Value;
                var elapsed = view.Time;

                // Only this system reads the time, so it is advanced in place. It is not derived from the duration:
                // an effect that gets prolonged must stay in Hold and not grow again.
                view.Time += deltaTime;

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
