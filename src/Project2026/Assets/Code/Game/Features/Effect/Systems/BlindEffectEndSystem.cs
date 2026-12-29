using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Effect.Systems
{
    // When the blindness ends, an entity without a view counts down the time the unit cannot be blinded again.
    public class BlindEffectEndSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _effects;
        private readonly IGroup<GameEntity> _recoveries;

        private readonly List<GameEntity> _buffer = new(64);

        public BlindEffectEndSystem()
        {
            var game = Contexts.sharedInstance.game;

            _effects = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TargetId,
                    GameMatcher.Duration,
                    GameMatcher.BlindDuration,
                    GameMatcher.Effect));

            _recoveries = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TargetId,
                    GameMatcher.Duration,
                    GameMatcher.BlindRecovery));
        }

        public void Execute()
        {
            EndRecoveries();
            EndEffects();
        }

        private void EndRecoveries()
        {
            var recoveries = _recoveries.GetEntities(_buffer);

            for (var i = 0; i < recoveries.Count; i++)
            {
                var recovery = recoveries[i];

                if (recovery.isDestructed || recovery.duration.Value > 0)
                    continue;

                var target = GetGameEntityById.Get(recovery.targetId.Value);

                if (target != null)
                    target.isBlindImmune = false;

                recovery.isDestructed = true;
            }
        }

        private void EndEffects()
        {
            var effects = _effects.GetEntities(_buffer);

            for (var i = 0; i < effects.Count; i++)
            {
                var effect = effects[i];

                if (effect.isDestructed || effect.duration.Value > 0)
                    continue;

                var target = GetGameEntityById.Get(effect.targetId.Value);

                if (target != null)
                {
                    target.isBlindDebuff = false;

                    if (!target.isDead && effect.hasBlindImmunity && effect.blindImmunity.Value > 0f)
                    {
                        var recovery = CreateGameEntity.Empty();

                        recovery.AddTargetId(target.id.Value);
                        recovery.AddDuration(effect.blindImmunity.Value);
                        recovery.isBlindRecovery = true;
                        target.isBlindImmune = true;
                    }
                }

                effect.isDestructed = true;
            }
        }
    }
}
