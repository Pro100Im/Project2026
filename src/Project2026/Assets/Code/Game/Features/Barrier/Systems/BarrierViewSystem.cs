using Code.Game.Common.Time;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Barrier.Systems
{
    /// <summary>Sprite of a barrier: it grows, stands, shows cracks once it is hit and falls apart when it dies.</summary>
    public class BarrierViewSystem : IExecuteSystem
    {
        private readonly ITimeService _timeService;
        private readonly IGroup<GameEntity> _barriers;

        private readonly List<GameEntity> _buffer = new(32);

        public BarrierViewSystem(ITimeService timeService)
        {
            _timeService = timeService;

            _barriers = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.BarrierView,
                    GameMatcher.SpriteRenderer,
                    GameMatcher.CurrentHealth,
                    GameMatcher.MaxHealth));
        }

        public void Execute()
        {
            var barriers = _barriers.GetEntities(_buffer);

            for (var i = 0; i < barriers.Count; i++)
            {
                var barrier = barriers[i];
                var renderer = barrier.spriteRenderer.Value;
                var sprite = PickSprite(barrier);

                if (sprite != null && renderer.sprite != sprite)
                    renderer.sprite = sprite;

                if (barrier.isDead)
                    barrier.barrierView.BreakAge += _timeService.DeltaTime;
                else
                    barrier.barrierView.Age += _timeService.DeltaTime;
            }
        }

        private static Sprite PickSprite(GameEntity barrier)
        {
            var view = barrier.barrierView;

            if (barrier.isDead)
                return PickFrame(view.Break, view.BreakAge, view.BreakTime);

            if (barrier.currentHealth.Value < barrier.maxHealth.Value)
                return view.Cracked;

            return view.Age < view.GrowTime ? PickFrame(view.Grow, view.Age, view.GrowTime) : view.Whole;
        }

        private static Sprite PickFrame(Sprite[] frames, float age, float time)
        {
            if (frames == null || frames.Length == 0)
                return null;

            var index = time > 0f ? (int)(age / time * frames.Length) : frames.Length - 1;

            return frames[Mathf.Clamp(index, 0, frames.Length - 1)];
        }
    }
}
