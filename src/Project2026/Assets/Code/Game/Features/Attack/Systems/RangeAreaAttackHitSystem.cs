using Code.Game.Features.Audio;
using Code.Game.Common.Entity;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Code.Game.Features.Tower;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Attack.Systems
{
    public class RangeAreaAttackHitSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _maps;
        private readonly IGroup<GameEntity> _attacks;
        private readonly IGroup<GameEntity> _options;

        private readonly List<GameEntity> _attacksBuffer = new(Code.Game.Features.Level.LevelBuffers.DefaultCapacity);
        private readonly List<GameEntity> _optionsBuffer = new(8);

        public RangeAreaAttackHitSystem()
        {
            var gameContext = Contexts.sharedInstance.game;

            _maps = gameContext.GetGroup(GameMatcher.Arena);

            _attacks = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.OwnerId,
                    GameMatcher.TargetId,
                    GameMatcher.Team,
                    GameMatcher.TrajectoryPathProgress,
                    GameMatcher.AreaAttack));

            _options = TowerPrice.Options(gameContext);
        }

        public void Execute()
        {
            var mapEntity = _maps.GetSingleEntity();

            if (mapEntity == null) 
                return;

            var arena = mapEntity.arena.Value;
            var attacks = _attacks.GetEntities(_attacksBuffer);
            var options = _options.GetEntities(_optionsBuffer);

            for (int i = 0; i < attacks.Count; i++)
            {
                var attack = attacks[i];

                if (attack.trajectoryPathProgress.Value < 1)
                    continue;

                ApplySplashDamage(attack, arena, RadiusScale(attack, options));
                AudioRequests.Play(SoundId.Explosion);

                attack.isDestructed = true;
            }
        }

        // The area radius research of the tower that fired the projectile widens the explosion.
        private static float RadiusScale(GameEntity attack, List<GameEntity> options)
        {
            var tower = GetGameEntityById.Get(attack.ownerId.Value);
            var bonus = tower != null && tower.isTower ? TowerPrice.Bonus(tower, options) : null;

            return bonus == null ? 1f : 1f + bonus.AreaRadius;
        }

        private void ApplySplashDamage(GameEntity attack, LevelArena arena, float radiusScale)
        {
            // AreaAttack is configured in cells (same as AbilityRadius); everything below works in world units.
            var worldRadius = attack.areaAttack.Value * radiusScale * arena.CellSize;
            var sqrSplash = worldRadius * worldRadius;
            Vector2 impactPos = attack.targetPoint.Value;

            // The explosion happens where the projectile landed, even if the main target escaped or died.
            CreateImpactEffect(attack, impactPos, worldRadius);

            // Units are registered by cell footprint while their sprite position is offset from it,
            // so the search box is padded by a couple of cells.
            var searchRange = worldRadius + arena.CellSize * 2f;

            var candidates = arena.Query(
                impactPos.x - searchRange,
                impactPos.y - searchRange,
                impactPos.x + searchRange,
                impactPos.y + searchRange);

            for (var j = 0; j < candidates; j++)
            {
                var unitId = arena.QueryResults[j];

                if (unitId == attack.ownerId.Value)
                    continue;

                var other = GetGameEntityById.Get(unitId);

                if (other == null || other.isDead || !other.hasTeam || other.team.Value == attack.team.Value || !other.hasCurrentCell)
                    continue;

                // Same impact-point metric as projectile aim, so a direct hit on the target is distance 0.
                var hitPoint = TargetService.GetImpactPoint(other, arena, impactPos);

                if ((hitPoint - impactPos).sqrMagnitude <= sqrSplash)
                    CreateDamageRequest(attack, unitId, hitPoint);
            }
        }

        private static void CreateImpactEffect(GameEntity attack, Vector2 impactPos, float worldRadius)
        {
            var effect = CreateGameEntity.Empty();

            effect.AddOwnerId(attack.ownerId.Value);
            effect.AddTargetPoint(impactPos);
            effect.AddAreaRadius(worldRadius);
            effect.isDamageEffectRequest = true;
            effect.isDestructed = true;
        }

        private static void CreateDamageRequest(GameEntity attack, int targetId, Vector2 hitPoint)
        {
            var damage = CreateGameEntity.Empty();

            damage.AddOwnerId(attack.ownerId.Value);
            damage.AddTargetId(targetId);
            damage.AddTargetPoint(hitPoint);
            damage.AddTotalDamage(0);
            damage.isDamageRequest = true;
            damage.isAreaDamage = true;

            var damageEffect = CreateGameEntity.Empty();

            damageEffect.AddOwnerId(attack.id.Value);
            damageEffect.AddTargetId(targetId);
            damageEffect.AddTargetPoint(hitPoint);
            damageEffect.isEffectCheckRequest = true;
        }
    }
}