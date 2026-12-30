using Code.Game.Common.Entity;
using Code.Game.Features.Attack;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Heal.Systems
{
    /// <summary>
    /// Starts a heal cast when the target is in range and the heal is off cooldown. The cast reuses the attack
    /// action state (Attacking + AttackDirection + AttackHitPending), so movement hold, the animator and
    /// AttackActionCompleteSystem treat it like an attack.
    /// </summary>
    public class HealStartSystem : IExecuteSystem
    {
        private readonly TargetService _targetService;

        private readonly IGroup<GameEntity> _healers;
        private readonly IGroup<GameEntity> _maps;

        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        public HealStartSystem(TargetService targetService)
        {
            var gameContext = Contexts.sharedInstance.game;

            _targetService = targetService;

            _healers = gameContext.GetGroup(GameMatcher.AllOf(
                GameMatcher.Healer,
                GameMatcher.HealAvailable,
                GameMatcher.HealTargetId,
                GameMatcher.HealRange,
                GameMatcher.HealCooldown,
                GameMatcher.HealDuration,
                GameMatcher.Transform,
                GameMatcher.CurrentCell,
                GameMatcher.Team,
                GameMatcher.Id));

            _maps = gameContext.GetGroup(GameMatcher.Arena);
        }

        public void Execute()
        {
            var mapEntity = _maps.GetSingleEntity();

            if (mapEntity == null)
                return;

            var arena = mapEntity.arena.Value;
            var healers = _healers.GetEntities(LevelBuffers.Fit(_buffer, arena));

            for (var i = 0; i < healers.Count; i++)
            {
                var healer = healers[i];

                if (healer.isAttacking
                    || healer.isBlocking
                    || healer.isDead
                    || healer.isFreezeDebuff
                    || healer.isBlindDebuff
                    || healer.isMicroStunDebuff
                    || healer.isPolymorphDebuff)
                    continue;

                var targetId = healer.healTargetId.Value;
                var target = GetGameEntityById.Get(targetId);

                if (!SelectHealTargetSystem.IsValidHealTarget(target, healer))
                    continue;

                if (target != healer)
                {
                    if (!IsInRange(healer, target, arena))
                        continue;

                    Face(healer, target);
                }
                else
                {
                    SetDirection(healer, AttackDirection.Side);
                }

                healer.isAttacking = true;
                healer.isHealing = true;
                healer.isHealAvailable = false;

                if (healer.isMoving)
                    healer.isMoving = false;

                if (healer.hasVelocity)
                    healer.RemoveVelocity();

                var cast = CreateGameEntity.Empty();

                cast.AddOwnerId(healer.id.Value);
                cast.AddHealTargetId(targetId);
                cast.AddCooldown(healer.healCooldown.Value);
                cast.AddDuration(healer.healDuration.Value);
                cast.isHealCast = true;
                cast.isAttackHitPending = true;
            }
        }

        private static bool IsInRange(GameEntity healer, GameEntity target, LevelArena arena)
        {
            var range = healer.healRange.Value;
            var size = healer.hasUnitSize ? healer.unitSize.Value : Vector2Int.one;

            // Same cell test the heal slot is picked with, so a healer standing on its slot always casts.
            if (TargetService.CanFireFromCell(healer.currentCell.Value, target, range, size, arena))
                return true;

            var origin = healer.woldPos.Value;

            if (healer.hasUnitAnchorPoint)
                origin += healer.unitAnchorPoint.Value;

            var physicalRange = TargetService.GetPhysicalRange(range);

            return TargetService.GetSqrDistanceToTarget(origin, target, arena) <= physicalRange * physicalRange;
        }

        private void Face(GameEntity healer, GameEntity target)
        {
            var from = healer.woldPos.Value;
            var to = target.woldPos.Value;

            SetDirection(healer, _targetService.GetAttackDirection(from, to));

            var dx = to.x - from.x;

            if (!healer.hasSpriteRenderer || Mathf.Abs(dx) < 0.001f)
                return;

            var shouldFlipX = dx < 0f;
            var spriteRenderer = healer.spriteRenderer.Value;

            if (spriteRenderer.flipX != shouldFlipX)
                spriteRenderer.flipX = shouldFlipX;
        }

        private static void SetDirection(GameEntity healer, AttackDirection direction)
        {
            if (healer.hasAttackDirection)
                healer.ReplaceAttackDirection(direction);
            else
                healer.AddAttackDirection(direction);
        }
    }
}
