using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Barrier.Systems
{
    /// <summary>A barrier whose time is up loses its health and goes the usual way of the dead (DeathSystem).</summary>
    public class BarrierMeltSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _barriers;

        private readonly List<GameEntity> _buffer = new(32);

        public BarrierMeltSystem()
        {
            _barriers = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Barrier,
                    GameMatcher.Duration,
                    GameMatcher.CurrentHealth)
                .NoneOf(GameMatcher.Dead));
        }

        public void Execute()
        {
            var barriers = _barriers.GetEntities(_buffer);

            for (var i = 0; i < barriers.Count; i++)
            {
                if (barriers[i].duration.Value <= 0f && barriers[i].currentHealth.Value > 0)
                    barriers[i].ReplaceCurrentHealth(0);
            }
        }
    }
}
