using Code.Game.Common.Entity;
using Code.Game.Common.Look;
using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Attack.Systems
{
    public class AttackStartSystem : IExecuteSystem
    {
        private readonly TargetService _targetService;

        private readonly IGroup<GameEntity> _attackers;

        private readonly List<GameEntity> _attacksBuffer = new(86);

        public AttackStartSystem(TargetService targetService)
        {
            var gameContext = Contexts.sharedInstance.game;

            _targetService = targetService;

            _attackers = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Id,
                    GameMatcher.AttackCooldown,
                    GameMatcher.AttackDuration,
                    GameMatcher.Range,
                    GameMatcher.TargetId,
                    GameMatcher.CurrentCell,
                    GameMatcher.UnitSize));
        }

        public void Execute()
        {
            var attackers = _attackers.GetEntities(_attacksBuffer);

            for (var i = 0; i < attackers.Count; i++)
            {
                var attacker = attackers[i];

                if (!attacker.isAttackAvailable
                    || attacker.isAttacking
                    || attacker.isBlocking
                    || attacker.isDead
                    || attacker.isFreezeDebuff
                    || attacker.isBlindDebuff
                    || attacker.isMicroStunDebuff
                    || attacker.isPolymorphDebuff
                    || !attacker.hasTargetId)
                    continue;

                var targetId = attacker.targetId.Value;
                var target = GetGameEntityById.Get(targetId);

                if (target == null || target.isDead || !target.hasCurrentCell)
                    continue;

                if (attacker.isRangeAttack)
                {
                    if (!AttackProjectileHelper.CanFire(attacker))
                        continue;
                }
                else if (!IsOnAttackRing(attacker, target))
                {
                    continue;
                }

                ResolveAttackFacing(attacker, target, out var look, out var flipDx);

                if (attacker.hasUnitLook)
                    attacker.ReplaceUnitLook(look);
                else
                    look = LookDirection.Side;

                // The front and the back are never mirrored, or the weapon would jump from hand to hand.
                if (!attacker.isTower && attacker.hasSpriteRenderer && look == LookDirection.Side && flipDx != 0f)
                {
                    var shouldFlipX = flipDx < 0f;
                    var spriteRenderer = attacker.spriteRenderer.Value;

                    if (spriteRenderer.flipX != shouldFlipX)
                        spriteRenderer.flipX = shouldFlipX;
                }

                // A tower with a beam turns its head to the target before the windup.
                if (attacker.hasBeamAttack)
                    BeamHelper.FaceTarget(attacker, attacker.targetPoint.Value);

                attacker.isAttacking = true;
                attacker.isAttackAvailable = false;

                if (attacker.isMoving)
                    attacker.isMoving = false;

                if (attacker.hasVelocity)
                    attacker.RemoveVelocity();

                var entity = CreateGameEntity.Empty();

                entity.AddOwnerId(attacker.id.Value);
                entity.AddCooldown(attacker.attackCooldown.Value);
                entity.AddDuration(attacker.attackDuration.Value);

                entity.isMeleeAttack = attacker.isMeleeAttack;
                entity.isRangeAttack = attacker.isRangeAttack;
                entity.isAttackHitPending = true;
            }
        }

        private void ResolveAttackFacing(GameEntity attacker, GameEntity target, out LookDirection look, out float flipDx)
        {
            var worldDx = attacker.targetPoint.Value.x - attacker.attackerPoint.Value.x;
            var worldDy = attacker.targetPoint.Value.y - attacker.attackerPoint.Value.y;

            if ((worldDx * worldDx) + (worldDy * worldDy) >= 1e-6f)
            {
                look = _targetService.GetAttackLook(
                    attacker.attackerPoint.Value,
                    attacker.targetPoint.Value);
                flipDx = worldDx;
                return;
            }

            TargetService.GetFootprint(target, out var minX, out var minY, out var maxX, out var maxY);

            var cell = attacker.currentCell.Value;
            var dx = Mathf.Clamp(cell.x, minX, maxX) - cell.x;
            var dy = Mathf.Clamp(cell.y, minY, maxY) - cell.y;

            if (Mathf.Abs(dx) > Mathf.Abs(dy))
                look = LookDirection.Side;
            else
                look = dy > 0 ? LookDirection.Up : LookDirection.Down;

            flipDx = dx;
        }

        private bool IsOnAttackRing(GameEntity attacker, GameEntity target) =>
            TargetService.IsOnAttackRing(attacker, target);
    }
}
