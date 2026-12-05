using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Speed.Systems
{
    // A unit that appears while the battle runs fast (or comes back from the view pool) starts at the session's speed.
    public class AnimatorSpeedSystem : ReactiveSystem<GameEntity>
    {
        private readonly IGroup<GameEntity> _sessions;

        public AnimatorSpeedSystem() : base(Contexts.sharedInstance.game)
        {
            _sessions = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.GameSession,
                    GameMatcher.GameSpeed));
        }

        protected override void Execute(List<GameEntity> entities)
        {
            var session = _sessions.GetSingleEntity();

            if (session == null)
                return;

            var speed = session.isPause || session.isForcedPause ? 0f : session.gameSpeed.Value;

            for (var i = 0; i < entities.Count; i++)
            {
                var animator = entities[i].animator.Value;

                if (animator != null)
                    animator.speed = speed;
            }
        }

        protected override bool Filter(GameEntity entity) => entity.hasAnimator && !entity.isPlayerCastle;

        protected override ICollector<GameEntity> GetTrigger(IContext<GameEntity> context) =>
            context.CreateCollector(GameMatcher.Animator.Added());
    }
}
