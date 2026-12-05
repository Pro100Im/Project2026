using Code.Game.Common.Time;
using Code.Meta.Features.Game;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Speed.Systems
{
    // Switches the battle between normal and fast: the clock, the animators and the HUD button follow the session.
    public class GameSpeedSystem : ReactiveSystem<InputEntity>
    {
        private readonly ITimeService _timeService;
        private readonly GameScreen _gameScreen;
        private readonly IGroup<GameEntity> _sessions;
        private readonly IGroup<GameEntity> _animators;
        private readonly List<GameEntity> _animatorsBuffer = new(512);

        public GameSpeedSystem(ITimeService timeService, GameScreen gameScreen) : base(Contexts.sharedInstance.input)
        {
            var gameContext = Contexts.sharedInstance.game;

            _timeService = timeService;
            _gameScreen = gameScreen;

            _sessions = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.GameSession,
                    GameMatcher.GameSpeed));

            _animators = gameContext.GetGroup(GameMatcher
                .AllOf(GameMatcher.Animator)
                .NoneOf(GameMatcher.PlayerCastle));
        }

        protected override void Execute(List<InputEntity> entities)
        {
            for (var i = 0; i < entities.Count; i++)
            {
                entities[i].isGameSpeedToggleRequested = false;
                entities[i].isDestructed = true;
            }

            var session = _sessions.GetSingleEntity();

            if (session == null)
                return;

            var speed = session.gameSpeed.Value > GameSpeedValues.Normal
                ? GameSpeedValues.Normal
                : GameSpeedValues.Fast;

            session.ReplaceGameSpeed(speed);
            _timeService.TimeScale = speed;
            _gameScreen.SetSpeed(speed > GameSpeedValues.Normal);

            // A paused battle keeps its animators stopped: PauseSystem gives them the new speed on resume.
            if (session.isPause || session.isForcedPause)
                return;

            var animators = _animators.GetEntities(_animatorsBuffer);

            for (var i = 0; i < animators.Count; i++)
            {
                var animator = animators[i].animator.Value;

                if (animator != null)
                    animator.speed = speed;
            }
        }

        protected override bool Filter(InputEntity entity) => entity.isGameSpeedToggleRequested;

        protected override ICollector<InputEntity> GetTrigger(IContext<InputEntity> context) =>
            context.CreateCollector(InputMatcher.GameSpeedToggleRequested.Added());
    }
}
