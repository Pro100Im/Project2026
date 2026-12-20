using Code.Game.Common.Time;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Animator.Systems
{
    /// <summary>
    /// Plays the frames of SpriteOnce on the entity's SpriteRenderer once and holds the last one.
    /// </summary>
    public class SpriteOnceSystem : IExecuteSystem
    {
        private readonly ITimeService _timeService;

        private readonly IGroup<GameEntity> _entities;

        private readonly List<GameEntity> _buffer = new(16);

        public SpriteOnceSystem(ITimeService timeService)
        {
            _timeService = timeService;

            _entities = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.SpriteOnce,
                    GameMatcher.SpriteRenderer));
        }

        public void Execute()
        {
            var entities = _entities.GetEntities(_buffer);

            for (var i = 0; i < entities.Count; i++)
            {
                var once = entities[i].spriteOnce;
                var frames = once.Frames;

                if (frames == null || frames.Length == 0)
                    continue;

                var index = (int)(once.Time * once.Fps);
                var frame = frames[index < frames.Length ? index : frames.Length - 1];
                var renderer = entities[i].spriteRenderer.Value;

                if (renderer.sprite != frame)
                    renderer.sprite = frame;

                // Only this system reads the time, so it is advanced in place.
                once.Time += _timeService.DeltaTime;
            }
        }
    }
}
