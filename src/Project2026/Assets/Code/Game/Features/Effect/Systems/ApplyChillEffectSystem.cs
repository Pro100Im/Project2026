using Code.Game.Common.Entity;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Effect.Systems
{
    /// <summary>
    /// A chilled unit carries one chill effect: another hit prolongs it (and makes it stronger if the new chill
    /// slows more) instead of putting a second effect and a second view on the unit.
    /// </summary>
    public class ApplyChillEffectSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _effectRequests;
        private readonly IGroup<GameEntity> _chills;

        private readonly List<GameEntity> _effectRequestsBuffer = new(124);
        private readonly List<GameEntity> _chillsBuffer = new(124);

        public ApplyChillEffectSystem()
        {
            _effectRequests = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.OwnerId,
                    GameMatcher.TargetId,
                    GameMatcher.TargetPoint,
                    GameMatcher.EffectCheckRequest));

            _chills = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TargetId,
                    GameMatcher.Duration,
                    GameMatcher.ChillDuration,
                    GameMatcher.Effect));
        }

        public void Execute()
        {
            var effectRequests = _effectRequests.GetEntities(_effectRequestsBuffer);

            for (var i = 0; i < effectRequests.Count; i++)
            {
                var effectRequest = effectRequests[i];
                var effectEntity = GetGameEntityById.Get(effectRequest.ownerId.Value);
                var targetEntity = GetGameEntityById.Get(effectRequest.targetId.Value);

                if (effectEntity == null || targetEntity == null || !effectEntity.hasChillEffect || targetEntity.isDead)
                    continue;

                var config = effectEntity.chillEffect.Value;
                var active = targetEntity.isChillDebuff ? ActiveChill(targetEntity.id.Value) : null;

                if (active != null)
                {
                    Prolong(active, config);
                }
                else
                {
                    var entity = CreateGameEntity.Empty();

                    entity.AddOwnerId(effectEntity.ownerId.Value);
                    entity.AddTargetId(targetEntity.id.Value);
                    entity.AddSpawnPosition(effectRequest.targetPoint.Value);
                    entity.isEffect = true;
                    entity.isAttached = true;

                    foreach (var property in config.Properties)
                        property.Apply(entity);

                    entity.AddDuration(entity.chillDuration.Value);

                    targetEntity.isChillDebuff = true;
                }

                effectRequest.isDestructed = true;
            }
        }

        private GameEntity ActiveChill(int targetId)
        {
            // Read anew every time: a chill created for an earlier request of this frame must be found too.
            var chills = _chills.GetEntities(_chillsBuffer);

            for (var i = 0; i < chills.Count; i++)
            {
                var chill = chills[i];

                if (chill.targetId.Value == targetId && !chill.isDestructed && chill.duration.Value > 0)
                    return chill;
            }

            return null;
        }

        private static void Prolong(GameEntity active, EntityConfig config)
        {
            // The values of the new chill are read from its config, no entity is created for them.
            var duration = 0f;
            var slowing = 0f;

            foreach (var property in config.Properties)
            {
                if (property is StaticData.Property.ChillDurationProperty chillDuration)
                    duration = chillDuration.Duration;
                else if (property is StaticData.Property.MoveSlowingDownProperty moveSlowingDown)
                    slowing = moveSlowingDown.MoveSlowingDown;
            }

            if (duration > active.duration.Value)
                active.ReplaceDuration(duration);

            if (active.hasMoveSlowingDown && slowing > active.moveSlowingDown.Value)
                active.ReplaceMoveSlowingDown(slowing);
        }
    }
}
