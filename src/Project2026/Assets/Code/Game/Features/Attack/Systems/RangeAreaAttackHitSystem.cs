using Code.Game.Features.Audio;
using Code.Game.Common.Entity;
using Code.Game.Features.Level;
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
        private readonly List<AreaHit> _hits = new(LevelBuffers.DefaultCapacity);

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

                ApplySplashDamage(attack, arena, AreaHitHelper.RadiusScale(GetGameEntityById.Get(attack.ownerId.Value), options));
                AudioRequests.Play(SoundId.Explosion);

                attack.isDestructed = true;
            }
        }

        private void ApplySplashDamage(GameEntity attack, LevelArena arena, float radiusScale)
        {
            // AreaAttack is configured in cells (same as AbilityRadius); everything below works in world units.
            var worldRadius = attack.areaAttack.Value * radiusScale * arena.CellSize;
            Vector2 impactPos = attack.targetPoint.Value;

            // The explosion happens where the projectile landed, even if the main target escaped or died.
            AreaHitHelper.CreateImpactEffect(attack.ownerId.Value, impactPos, worldRadius);
            AreaHitHelper.Collect(arena, attack.team.Value, attack.ownerId.Value, impactPos, worldRadius, LevelBuffers.Fit(_hits, arena));

            for (var i = 0; i < _hits.Count; i++)
                CreateDamageRequest(attack, _hits[i].UnitId, _hits[i].Point);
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

            AreaHitHelper.CreateEffectCheck(attack.id.Value, targetId, hitPoint);
        }
    }
}
