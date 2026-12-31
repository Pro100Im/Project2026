using Code.Game.Common.Entity;
using Code.Game.Features.Tower;
using Code.Game.StaticData.Configs;
using Code.Game.StaticData.Property;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Effect.Systems
{
    /// <summary>
    /// A burning unit carries one combustion effect: another hit prolongs it instead of putting a second effect
    /// and a second view on the unit. Its damage ticks keep their rhythm.
    /// The burn duration research of the tower that fired the projectile lengthens the burn.
    /// </summary>
    public class ApplyCombustionEffectSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _effectRequests;
        private readonly IGroup<GameEntity> _combustions;
        private readonly IGroup<GameEntity> _options;

        private readonly List<GameEntity> _effectRequestsBuffer = new(124);
        private readonly List<GameEntity> _combustionsBuffer = new(124);
        private readonly List<GameEntity> _optionsBuffer = new(8);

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

            _options = TowerPrice.Options(Contexts.sharedInstance.game);
        }

        public void Execute()
        {
            var effectRequests = _effectRequests.GetEntities(_effectRequestsBuffer);

            if (effectRequests.Count == 0)
                return;

            var options = _options.GetEntities(_optionsBuffer);

            for (var i = 0; i < effectRequests.Count; i++)
            {
                var effectRequest = effectRequests[i];
                var effectEntity = GetGameEntityById.Get(effectRequest.ownerId.Value);
                var targetEntity = GetGameEntityById.Get(effectRequest.targetId.Value);

                if (effectEntity == null || targetEntity == null || !effectEntity.hasCombustionEffect || targetEntity.isDead)
                    continue;

                var config = effectEntity.combustionEffect.Value;
                var durationScale = DurationScale(effectEntity, options);
                var active = targetEntity.isCombustionDebuff ? ActiveCombustion(targetEntity.id.Value) : null;

                if (active != null)
                {
                    Prolong(active, config, durationScale);
                }
                else
                {
                    var entity = CreateGameEntity.Empty();

                    // The burn of a spell has no tower behind it: its owner is the cast.
                    entity.AddOwnerId(effectEntity.hasOwnerId ? effectEntity.ownerId.Value : effectEntity.id.Value);
                    entity.AddTargetId(targetEntity.id.Value);
                    entity.AddSpawnPosition(effectRequest.targetPoint.Value);
                    entity.isEffect = true;
                    entity.isAttached = true;

                    foreach (var property in config.Properties)
                        property.Apply(entity);

                    // The whole length of the burn is kept: Ignite deals the damage of all of it.
                    entity.ReplaceCombustionDuration(entity.combustionDuration.Value * durationScale);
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

        private static void Prolong(GameEntity active, EntityConfig config, float durationScale)
        {
            // The duration of the new combustion is read from its config, no entity is created for it.
            foreach (var property in config.Properties)
            {
                if (property is not CombustionDurationProperty combustionDuration)
                    continue;

                var duration = combustionDuration.Duration * durationScale;

                if (duration > active.combustionDuration.Value)
                    active.ReplaceCombustionDuration(duration);

                if (duration > active.duration.Value)
                    active.ReplaceDuration(duration);
            }
        }

        // The projectile's owner is the tower that fired it.
        private static float DurationScale(GameEntity projectile, List<GameEntity> options)
        {
            var tower = projectile.hasOwnerId ? GetGameEntityById.Get(projectile.ownerId.Value) : null;
            var bonus = tower != null && tower.isTower ? TowerPrice.Bonus(tower, options) : null;

            return bonus == null ? 1f : 1f + bonus.BurnDuration;
        }
    }
}
