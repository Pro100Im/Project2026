using Code.Game.Common.Entity;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Heal.Systems
{
    /// <summary>
    /// Moves healers through the shared SurroundSlot (marked HealSlot so combat slot systems leave it alone):
    /// away from an enemy that came too close, like a ranged unit; otherwise to a free cell inside heal range
    /// of the heal target. A healer that learned to attack and has nobody to heal is left to the combat systems.
    /// </summary>
    public class HealerPositionSystem : IExecuteSystem
    {
        // Retreat starts below RangedMinSafe (half the range) and the retreat cell is held until the enemy is this far.
        private const float RetreatHoldRatio = 0.75f;

        private readonly TargetService _targetService;

        private readonly IGroup<GameEntity> _healers;
        private readonly IGroup<GameEntity> _maps;

        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        public HealerPositionSystem(TargetService targetService)
        {
            var gameContext = Contexts.sharedInstance.game;

            _targetService = targetService;

            _healers = gameContext.GetGroup(GameMatcher.AllOf(
                GameMatcher.Healer,
                GameMatcher.HealRange,
                GameMatcher.GridMovement,
                GameMatcher.CurrentCell,
                GameMatcher.UnitSize,
                GameMatcher.Transform,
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

                if (healer.isDead || !healer.isMovementAvailable)
                {
                    ReleaseHealSlot(healer, arena);
                    continue;
                }

                if (healer.isAttacking)
                    continue;

                // With an attack and nobody to heal the healer fights like any ranged unit.
                if (!healer.hasHealTargetId && healer.hasRange)
                {
                    ReleaseHealSlot(healer, arena);
                    continue;
                }

                DropForeignSlot(healer, arena);

                var healerId = healer.id.Value;
                var range = healer.healRange.Value;
                var origin = GetOrigin(healer);
                var slotTarget = healer.isHealSlot ? GetGameEntityById.Get(healer.surroundTargetId.Value) : null;
                var retreating = IsEnemy(slotTarget, healer);
                var minSafe = TargetService.GetRangedMinSafePhysical(range);
                var threat = FindThreat(healer, origin, minSafe, arena);

                if (threat != null)
                {
                    // Already on the way to a retreat cell.
                    if (retreating && healer.currentCell.Value != healer.surroundSlot.Value)
                        continue;

                    if (TryRetreat(healer, threat, arena))
                        continue;
                }

                if (retreating)
                {
                    var hold = TargetService.GetPhysicalRange(range) * RetreatHoldRatio;

                    if (TargetService.GetSqrDistanceToTarget(origin, slotTarget, arena) < hold * hold)
                        continue;

                    ReleaseHealSlot(healer, arena);
                }

                if (!healer.hasHealTargetId || healer.healTargetId.Value == healerId)
                {
                    ReleaseHealSlot(healer, arena);
                    continue;
                }

                var targetId = healer.healTargetId.Value;
                var target = GetGameEntityById.Get(targetId);

                if (target == null || target.isDead || !target.hasCurrentCell)
                {
                    ReleaseHealSlot(healer, arena);
                    continue;
                }

                var size = healer.unitSize.Value;

                if (healer.isHealSlot
                    && healer.surroundTargetId.Value == targetId
                    && TargetService.CanFireFromCell(healer.surroundSlot.Value, target, range, size, arena))
                    continue;

                // Far side of the heal range first (keeps the healer back), then any free cell in range.
                if (_targetService.TryPickSurroundSlot(
                        healer.currentCell.Value,
                        target,
                        range,
                        size,
                        healerId,
                        arena,
                        out var slot,
                        preferMaxRange: true,
                        holdFirePosition: true)
                    || _targetService.TryPickSurroundSlot(
                        healer.currentCell.Value,
                        target,
                        range,
                        size,
                        healerId,
                        arena,
                        out slot))
                {
                    SetHealSlot(healer, slot, targetId, arena);
                    continue;
                }

                // No free cell in range: the target cannot be reached, look for another one.
                ReleaseHealSlot(healer, arena);
                healer.RemoveHealTargetId();
            }
        }

        private bool TryRetreat(GameEntity healer, GameEntity threat, LevelArena arena)
        {
            var currentCell = healer.currentCell.Value;

            if (!arena.TryGetCellWorld(currentCell, out var currentWorld))
                return false;

            if (!_targetService.TryPickSurroundSlot(
                    currentCell,
                    threat,
                    healer.healRange.Value,
                    healer.unitSize.Value,
                    healer.id.Value,
                    arena,
                    out var slot,
                    preferMaxRange: true))
                return false;

            if (slot == currentCell || !arena.TryGetCellWorld(slot, out var slotWorld))
                return false;

            var currentSqr = TargetService.GetSqrDistanceToTarget(currentWorld, threat, arena);
            var slotSqr = TargetService.GetSqrDistanceToTarget(slotWorld, threat, arena);

            if (slotSqr <= currentSqr)
                return false;

            SetHealSlot(healer, slot, threat.id.Value, arena);
            return true;
        }

        private static GameEntity FindThreat(GameEntity healer, Vector2 origin, float minSafe, LevelArena arena)
        {
            var scanHalf = minSafe + arena.CellSize;
            var bestSqr = minSafe * minSafe;
            GameEntity best = null;

            var candidates = arena.Query(
                origin.x - scanHalf,
                origin.y - scanHalf,
                origin.x + scanHalf,
                origin.y + scanHalf);

            for (var i = 0; i < candidates; i++)
            {
                var candidate = GetGameEntityById.Get(arena.QueryResults[i]);

                if (!IsEnemy(candidate, healer) || !candidate.isTargetable)
                    continue;

                var sqrDist = TargetService.GetSqrDistanceToTarget(origin, candidate, arena);

                if (sqrDist >= bestSqr)
                    continue;

                bestSqr = sqrDist;
                best = candidate;
            }

            return best;
        }

        private static bool IsEnemy(GameEntity other, GameEntity healer)
        {
            return other != null
                && !other.isDead
                && other.hasCurrentCell
                && other.hasTeam
                && other.team.Value != Team.None
                && other.team.Value != healer.team.Value;
        }

        /// <summary>A combat or rally slot left on a healer that now heals: free it, the heal slot replaces it.</summary>
        private static void DropForeignSlot(GameEntity healer, LevelArena arena)
        {
            if (healer.isHealSlot)
            {
                // The claim was stolen or the slot was removed by a combat system.
                if (!healer.hasSurroundSlot
                    || !healer.hasSurroundTargetId
                    || arena.SurroundOwnerAt(healer.surroundSlot.Value) != healer.id.Value)
                    ReleaseHealSlot(healer, arena);

                return;
            }

            ReleaseSlot(healer, arena);
        }

        private static void SetHealSlot(GameEntity healer, Vector3Int slot, int slotTargetId, LevelArena arena)
        {
            var healerId = healer.id.Value;

            if (healer.hasSurroundSlot && healer.surroundSlot.Value != slot)
                arena.ReleaseSurround(healer.surroundSlot.Value, healerId);

            arena.ClaimSurround(slot, healerId);

            healer.ReplaceSurroundSlot(slot);
            healer.ReplaceSurroundTargetId(slotTargetId);
            healer.isHealSlot = true;
        }

        private static void ReleaseHealSlot(GameEntity healer, LevelArena arena)
        {
            if (!healer.isHealSlot)
                return;

            ReleaseSlot(healer, arena);
            healer.isHealSlot = false;
        }

        private static void ReleaseSlot(GameEntity healer, LevelArena arena)
        {
            if (healer.hasSurroundSlot)
            {
                arena.ReleaseSurround(healer.surroundSlot.Value, healer.id.Value);
                healer.RemoveSurroundSlot();
            }

            if (healer.hasSurroundTargetId)
                healer.RemoveSurroundTargetId();
        }

        private static Vector2 GetOrigin(GameEntity healer)
        {
            var origin = healer.woldPos.Value;

            if (healer.hasUnitAnchorPoint)
                origin += healer.unitAnchorPoint.Value;

            return origin;
        }
    }
}
