using Code.Game.Common.Time;
using Code.Game.Features.Audio;
using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Ability.Systems
{
    /// <summary>
    /// Holds back a cast with AbilityDelay: the effect appears at once, the hit comes when the time is up. Then the
    /// component is removed and AbilityCastSystem, which runs next, picks the targets that are in the area by now.
    /// </summary>
    public class AbilityDelaySystem : IExecuteSystem
    {
        private readonly ITimeService _timeService;
        private readonly IGroup<GameEntity> _casts;
        private readonly List<GameEntity> _buffer = new(8);

        public AbilityDelaySystem(ITimeService timeService)
        {
            _timeService = timeService;

            _casts = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.AbilityCastRequest,
                    GameMatcher.AbilityDelay,
                    GameMatcher.AbilityRadius,
                    GameMatcher.TargetPoint)
                .NoneOf(GameMatcher.Destructed));
        }

        public void Execute()
        {
            var casts = _casts.GetEntities(_buffer);

            for (var i = 0; i < casts.Count; i++)
            {
                var cast = casts[i];

                if (!cast.hasAbilityDelayState)
                {
                    Begin(cast);
                    continue;
                }

                cast.abilityDelayState.Timer += _timeService.DeltaTime;

                if (cast.abilityDelayState.Timer >= cast.abilityDelay.Duration)
                    cast.RemoveAbilityDelay();
            }
        }

        private static void Begin(GameEntity cast)
        {
            cast.AddAbilityDelayState(0f);

            var radius = cast.abilityRadius.Value * TargetService.CellSize;
            AbilityHitHelper.SpawnEffect(cast.abilityDelay.Effect, cast.targetPoint.Value, radius);
            AudioRequests.Play(SoundId.AbilityCast);
        }
    }
}
