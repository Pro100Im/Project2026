using Code.Game.Common.Entity;
using Code.Game.StaticData.Configs;
using Code.Game.StaticData.Property;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Effect.Systems
{
    /// <summary>
    /// Shocks the unit: it takes more damage from everything (ShockDamageSystem). A shocked unit carries one shock:
    /// another hit prolongs it, and makes it stronger if the new one is.
    /// </summary>
    public class ApplyShockEffectSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _requests;
        private readonly IGroup<GameEntity> _shocks;

        private readonly List<GameEntity> _requestsBuffer = new(124);
        private readonly List<GameEntity> _shocksBuffer = new(124);

        public ApplyShockEffectSystem()
        {
            var game = Contexts.sharedInstance.game;

            _requests = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.OwnerId,
                    GameMatcher.TargetId,
                    GameMatcher.TargetPoint,
                    GameMatcher.EffectCheckRequest));

            _shocks = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TargetId,
                    GameMatcher.Duration,
                    GameMatcher.ShockDuration,
                    GameMatcher.ShockPower,
                    GameMatcher.Effect));
        }

        public void Execute()
        {
            var requests = _requests.GetEntities(_requestsBuffer);

            for (var i = 0; i < requests.Count; i++)
            {
                var request = requests[i];
                var source = GetGameEntityById.Get(request.ownerId.Value);
                var target = GetGameEntityById.Get(request.targetId.Value);

                if (source == null || target == null || !source.hasShockEffect || target.isDead)
                    continue;

                request.isDestructed = true;

                var config = source.shockEffect.Value;
                var shock = target.hasShockDebuff ? ActiveShock(target.id.Value) : null;

                if (shock != null)
                    Prolong(shock, config);
                else
                    shock = Create(source, target, request, config);

                target.ReplaceShockDebuff(shock.shockPower.Value, target.hasShockDebuff ? target.shockDebuff.Carry : 0f);
            }
        }

        private static GameEntity Create(GameEntity source, GameEntity target, GameEntity request, EntityConfig config)
        {
            var effect = CreateGameEntity.Empty();

            effect.AddOwnerId(source.id.Value);
            effect.AddTargetId(target.id.Value);
            effect.AddSpawnPosition(request.targetPoint.Value);
            effect.isEffect = true;
            effect.isAttached = true;

            foreach (var property in config.Properties)
                property.Apply(effect);

            effect.AddDuration(effect.shockDuration.Value);

            return effect;
        }

        private GameEntity ActiveShock(int targetId)
        {
            // Read anew every time: a shock created for an earlier request of this frame must be found too.
            var shocks = _shocks.GetEntities(_shocksBuffer);

            for (var i = 0; i < shocks.Count; i++)
            {
                if (shocks[i].targetId.Value == targetId && !shocks[i].isDestructed)
                    return shocks[i];
            }

            return null;
        }

        private static void Prolong(GameEntity shock, EntityConfig config)
        {
            // The values of the new shock are read from its config, no entity is created for them.
            foreach (var property in config.Properties)
            {
                if (property is ShockDurationProperty duration && duration.Duration > shock.duration.Value)
                    shock.ReplaceDuration(duration.Duration);
                else if (property is ShockPowerProperty power && power.Power > shock.shockPower.Value)
                    shock.ReplaceShockPower(power.Power);
            }
        }
    }
}
