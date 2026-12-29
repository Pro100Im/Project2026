using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Effect.Systems
{
    // Runs before ApplyMicroStunEffectSystem: a stun that ends in the frame of a new hit must not take the new one with it.
    public class MicroStunEffectEndSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _effects;
        private readonly List<GameEntity> _buffer = new(124);

        public MicroStunEffectEndSystem() =>
            _effects = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TargetId,
                    GameMatcher.Duration,
                    GameMatcher.MicroStunDuration,
                    GameMatcher.Effect));

        public void Execute()
        {
            var effects = _effects.GetEntities(_buffer);

            for (var i = 0; i < effects.Count; i++)
            {
                var effect = effects[i];

                if (effect.isDestructed)
                    continue;

                var target = GetGameEntityById.Get(effect.targetId.Value);

                if (target != null && !target.isDead && effect.duration.Value > 0)
                    continue;

                if (target != null)
                    target.isMicroStunDebuff = false;

                effect.isDestructed = true;
            }
        }
    }
}
