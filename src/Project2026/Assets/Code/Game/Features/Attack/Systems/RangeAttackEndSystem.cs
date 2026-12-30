using Code.Game.Common.Entity;
using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Attack.Systems
{
    public class RangeAttackEndSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _rangeAttacks;
        private readonly IGroup<GameEntity> _maps;
        // Distance between the start points of the arrows of one volley, world units.
        private const float VolleySpacing = 0.16f;

        private readonly List<GameEntity> _attacksBuffer = new(86);
        private readonly List<int> _volleyTargets = new(8);

        public RangeAttackEndSystem()
        {
            var gameContext = Contexts.sharedInstance.game;

            _rangeAttacks = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.OwnerId,
                    GameMatcher.Cooldown,
                    GameMatcher.Duration,
                    GameMatcher.RangeAttack));

            _maps = gameContext.GetGroup(GameMatcher.Arena);
        }

        public void Execute()
        {
            var attacks = _rangeAttacks.GetEntities(_attacksBuffer);

            for (var i = 0; i < attacks.Count; i++)
            {
                var attack = attacks[i];

                if (attack.isAttackHitPending)
                {
                    if (attack.duration.Value > 0)
                        continue;

                    attack.isAttackHitPending = false;

                    var entity = GetGameEntityById.Get(attack.ownerId.Value);

                    if (entity != null && !entity.isDead && entity.isTower)
                    {
                        // A tower whose windup ends with nothing to hit drops the attack instead of
                        // playing an empty shot through the whole cooldown.
                        if (!TryFireTower(entity))
                        {
                            CancelAttack(attack, entity);
                            continue;
                        }

                        FireVolley(entity);
                    }
                    else if (entity == null || entity.isDead || entity.isBlindDebuff || entity.isMicroStunDebuff || entity.isPolymorphDebuff || !entity.hasTargetId)
                    {
                        if (entity != null && !entity.isDead)
                        {
                            entity.isAttacking = false;
                            entity.isAttackAnimStarted = false;
                        }
                    }
                    else
                    {
                        var target = GetGameEntityById.Get(entity.targetId.Value);

                        if (target != null && !target.isDead)
                            AttackProjectileHelper.TryFire(entity);
                    }
                }

                if (attack.isAttackHitPending || attack.cooldown.Value > 0)
                    continue;

                var owner = GetGameEntityById.Get(attack.ownerId.Value);

                if (owner != null)
                    owner.isAttackAvailable = true;

                attack.isDestructed = true;
            }
        }

        /// <summary>
        /// Fires at the tower's target; if that target can no longer be hit (left the range during the windup,
        /// became untargetable), switches to the closest enemy that can be hit and fires at it.
        /// </summary>
        private bool TryFireTower(GameEntity tower)
        {
            if (tower.hasTargetId)
            {
                var target = GetGameEntityById.Get(tower.targetId.Value);

                if (TargetService.IsValidCombatTarget(target, tower.team.Value)
                    && AttackProjectileHelper.TryFire(tower))
                    return true;
            }

            var mapEntity = _maps.GetSingleEntity();

            if (mapEntity == null || !tower.hasTeam || !tower.hasRange)
                return false;

            var arena = mapEntity.arena.Value;
            var newTargetId = TargetService.FindClosestShootableTarget(tower, arena);

            if (newTargetId == -1)
                return false;

            tower.ReplaceTargetId(newTargetId);
            TargetService.UpdateAim(tower, GetGameEntityById.Get(newTargetId), arena);

            return AttackProjectileHelper.TryFire(tower);
        }

        /// <summary>
        /// The rest of a MultiShot tower's arrows: each goes to the closest enemy in range no other arrow of the
        /// volley took, and to the main target when there are no more.
        /// </summary>
        private void FireVolley(GameEntity tower)
        {
            if (!tower.hasMultiShot || tower.hasBeamAttack || tower.hasChainAttack)
                return;

            var mapEntity = _maps.GetSingleEntity();

            if (mapEntity == null)
                return;

            var arena = mapEntity.arena.Value;
            var origin = TargetService.GetAttackOrigin(tower);
            var mainTargetId = tower.targetId.Value;

            _volleyTargets.Clear();
            _volleyTargets.Add(mainTargetId);

            for (var i = 1; i < tower.multiShot.Value; i++)
            {
                var targetId = TargetService.FindClosestShootableTarget(tower, arena, _volleyTargets);
                Vector2 aimPoint = tower.targetPoint.Value;

                if (targetId == -1)
                {
                    targetId = mainTargetId;
                }
                else
                {
                    _volleyTargets.Add(targetId);
                    aimPoint = TargetService.GetImpactPoint(GetGameEntityById.Get(targetId), arena, origin);
                }

                // Right, left, farther right...: arrows at one target do not merge into one.
                var side = (i + 1) / 2 * (i % 2 == 1 ? VolleySpacing : -VolleySpacing);

                AttackProjectileHelper.FireExtra(tower, targetId, aimPoint, side);
            }
        }

        private static void CancelAttack(GameEntity attack, GameEntity owner)
        {
            owner.isAttacking = false;
            owner.isAttackAnimStarted = false;
            owner.isAttackAvailable = true;

            attack.isDestructed = true;
        }
    }
}
