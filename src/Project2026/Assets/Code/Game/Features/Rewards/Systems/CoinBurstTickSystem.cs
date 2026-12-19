using Code.Game.Common.Time;
using Code.Game.Features.Level;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Rewards.Systems
{
    /// <summary>Ages coin bursts and destroys them when the coins have faded.</summary>
    public class CoinBurstTickSystem : IExecuteSystem
    {
        private readonly ITimeService _timeService;
        private readonly BattleOverlayConfig _config;
        private readonly IGroup<GameEntity> _bursts;
        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        public CoinBurstTickSystem(ITimeService timeService, BattleOverlayConfig config)
        {
            _timeService = timeService;
            _config = config;
            _bursts = Contexts.sharedInstance.game.GetGroup(GameMatcher.CoinBurstAge);
        }

        public void Execute()
        {
            var deltaTime = _timeService.DeltaTime;
            var duration = _config != null ? _config.CoinDuration : 1f;
            var bursts = _bursts.GetEntities(_buffer);

            for (var i = 0; i < bursts.Count; i++)
            {
                var burst = bursts[i];

                // Mutated in place: render data, nothing reacts to it.
                burst.coinBurstAge.Value += deltaTime;

                if (burst.coinBurstAge.Value >= duration)
                    burst.isDestructed = true;
            }
        }
    }
}
