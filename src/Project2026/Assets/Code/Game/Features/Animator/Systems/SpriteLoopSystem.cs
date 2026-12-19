using Code.Game.Common.Time;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Animator.Systems
{
    /// <summary>
    /// Loops the frames of SpriteLoop on the entity's SpriteRenderer. Entities are out of step with each other.
    /// </summary>
    public class SpriteLoopSystem : IExecuteSystem
    {
        private const float PhaseStep = 0.37f;

        private readonly ITimeService _timeService;

        private readonly IGroup<GameEntity> _entities;

        private readonly List<GameEntity> _buffer = new(86);

        private float _time;

        public SpriteLoopSystem(ITimeService timeService)
        {
            _timeService = timeService;

            _entities = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Id,
                    GameMatcher.SpriteLoop,
                    GameMatcher.SpriteRenderer));
        }

        public void Execute()
        {
            _time += _timeService.DeltaTime;

            var entities = _entities.GetEntities(_buffer);

            for (var i = 0; i < entities.Count; i++)
            {
                var entity = entities[i];
                var frames = entity.spriteLoop.Frames;

                if (frames == null || frames.Length == 0)
                    continue;

                var index = (int)((_time * entity.spriteLoop.Fps) + (entity.id.Value * PhaseStep * frames.Length));
                var frame = frames[index % frames.Length];

                if (entity.hasSprite && entity.sprite.Value == frame)
                    continue;

                entity.ReplaceSprite(frame);
                entity.spriteRenderer.Value.sprite = frame;
            }
        }
    }
}
