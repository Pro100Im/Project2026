using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Ability.Systems
{
    /// <summary>
    /// Calls off the spell being aimed when the battle is won or lost. AbilityCancelSystem can't do it:
    /// GameplayFeature no longer runs by then.
    /// </summary>
    public class AbilityGameEndCancelSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _endedSessions;
        private readonly IGroup<GameEntity> _targeting;

        private readonly List<GameEntity> _targetingBuffer = new(2);

        public AbilityGameEndCancelSystem()
        {
            var gameContext = Contexts.sharedInstance.game;

            _endedSessions = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.GameSession,
                    GameMatcher.ForcedPause));

            _targeting = gameContext.GetGroup(GameMatcher
                .AllOf(GameMatcher.AbilityTargeting)
                .NoneOf(GameMatcher.Destructed));
        }

        public void Execute()
        {
            if (_endedSessions.count == 0 || _targeting.count == 0)
                return;

            var targeting = _targeting.GetEntities(_targetingBuffer);

            for (var i = 0; i < targeting.Count; i++)
            {
                var entity = targeting[i];

                entity.isAbilityTargeting = false;
                entity.isAbilityRangeShowed = false;
                entity.isDestructed = true;
            }
        }
    }
}
