using Code.Game.Common.Entity;
using Code.Game.StaticData.Configs;
using Code.Game.StaticData.Property;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Effect.Systems
{
    /// <summary>
    /// A burning unit carries one combustion effect: another hit prolongs it instead of putting a second effect
    /// and a second view on the unit. Its damage ticks keep their rhythm.
    /// </summary>
    public class ApplyCombustionEffectSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _effectRequests;
        private readonly IGroup<GameEntity> _combustions;

        private readonly List<GameEntity> _effectRequestsBuffer = new(124);
        private readonly List<GameEntity> _combustionsBuffer = new(124);

        public ApplyCombustionEffectSystem()
        {
            _effectRequests = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.OwnerId,
                    GameMatcher.TargetId,
                    GameMatcher.TargetPoint,
                    GameMatcher.EffectCheckRequest));

            _combustions = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TargetId,
                    GameMatcher.Duration,
                    GameMatcher.CombustionDuration,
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

                if (effectEntity == null || targetEntity == null || !effectEntity.hasCombustionEffect || targetEntity.isDead)
                    continue;

                var config = effectEntity.combustionEffect.Value;
                var active = targetEntity.isCombustionDebuff ? ActiveCombustion(targetEntity.id.Value) : null;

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

                    entity.AddDuration(entity.combustionDuration.Value);
                    entity.AddCooldown(entity.combustionCoolDown.Value);

                    targetEntity.isCombustionDebuff = true;
                }

                effectRequest.isDestructed = true;
            }
        }

        private GameEntity ActiveCombustion(int targetId)
        {
            // Read anew every time: a combustion created for an earlier request of this frame must be found too.
            var combustions = _combustions.GetEntities(_combustionsBuffer);

            for (var i = 0; i < combustions.Count; i++)
            {
                var combustion = combustions[i];

                if (combustion.targetId.Value == targetId && !combustion.isDestructed && combustion.duration.Value > 0)
                    return combustion;
            }

            return null;
        }

        private static void Prolong(GameEntity active, EntityConfig config)
        {
            // The duration of the new combustion is read from its config, no entity is created for it.
            foreach (var property in config.Properties)
            {
                if (property is CombustionDurationProperty combustionDuration
                    && combustionDuration.Duration > active.duration.Value)
                    active.ReplaceDuration(combustionDuration.Duration);
            }
        }
    }
}
