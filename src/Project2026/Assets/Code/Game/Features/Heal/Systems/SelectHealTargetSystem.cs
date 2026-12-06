using Code.Game.Common.Entity;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Heal.Systems
{
    /// <summary>
    /// Healers pick the nearest wounded allied unit inside their detection range. The healer itself is a
    /// fallback target, and only with <c>SelfHeal</c> (research).
    /// </summary>
    public class SelectHealTargetSystem : IExecuteSystem
    {
        private const float HoldRangeMultiplier = 1.15f;
        private const float SwitchCloserRatio = 0.7f;
        private const int RescanStaggerFrames = 15;

        private readonly IGroup<GameEntity> _healers;
        private readonly IGroup<GameEntity> _maps;

        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        public SelectHealTargetSystem()
        {
            var gameContext = Contexts.sharedInstance.game;

            _healers = gameContext.GetGroup(GameMatcher.AllOf(
                GameMatcher.Healer,
                GameMatcher.HealDetectionRange,
                GameMatcher.Id,
                GameMatcher.Team,
                GameMatcher.Transform,
                GameMatcher.CurrentCell));

            _maps = gameContext.GetGroup(GameMatcher.Arena);
        }

        public void Execute()
        {
            var mapEntity = _maps.GetSingleEntity();

            if (mapEntity == null)
                return;

            var arena = mapEntity.arena.Value;
            var healers = _healers.GetEntities(LevelBuffers.Fit(_buffer, arena));
            var frame = Time.frameCount;

            for (var i = 0; i < healers.Count; i++)
            {
                var healer = healers[i];

                if (healer.isDead)
                {
                    if (healer.hasHealTargetId)
                        healer.RemoveHealTargetId();

                    continue;
                }

                var healerId = healer.id.Value;
                var origin = GetOrigin(healer);
                var detectionPhysical = TargetService.GetPhysicalRange(healer.healDetectionRange.Value);
                var holdPhysical = detectionPhysical * HoldRangeMultiplier;
                var currentSqr = float.MaxValue;

                if (healer.hasHealTargetId)
                {
                    var current = GetGameEntityById.Get(healer.healTargetId.Value);

                    if (IsValidHealTarget(current, healer))
                        currentSqr = current == healer ? 0f : TargetService.GetSqrDistanceToTarget(origin, current, arena);

                    if (currentSqr > holdPhysical * holdPhysical)
                    {
                        healer.RemoveHealTargetId();
                        currentSqr = float.MaxValue;
                    }
                }

                var healsSelf = healer.hasHealTargetId && healer.healTargetId.Value == healerId;

                // A healer busy with itself looks for an ally every step; otherwise rescans are staggered.
                if (healer.hasHealTargetId && !healsSelf && (frame + healerId) % RescanStaggerFrames != 0)
                    continue;

                var bestId = -1;
                var bestSqr = float.MaxValue;
                var scanHalf = detectionPhysical + arena.CellSize;
                var sqrDetection = detectionPhysical * detectionPhysical;

                var candidates = arena.Query(
                    origin.x - scanHalf,
                    origin.y - scanHalf,
                    origin.x + scanHalf,
                    origin.y + scanHalf);

                for (var j = 0; j < candidates; j++)
                {
                    var candidateId = arena.QueryResults[j];

                    if (candidateId == healerId)
                        continue;

                    var candidate = GetGameEntityById.Get(candidateId);

                    if (!IsValidHealTarget(candidate, healer))
                        continue;

                    var sqrDist = TargetService.GetSqrDistanceToTarget(origin, candidate, arena);

                    if (sqrDist > sqrDetection || sqrDist >= bestSqr)
                        continue;

                    bestSqr = sqrDist;
                    bestId = candidateId;
                }

                if (bestId == -1)
                {
                    if (!healer.hasHealTargetId && IsValidHealTarget(healer, healer))
                        healer.AddHealTargetId(healerId);

                    continue;
                }

                if (!healer.hasHealTargetId)
                {
                    healer.AddHealTargetId(bestId);
                    continue;
                }

                if (healer.healTargetId.Value == bestId)
                    continue;

                // Allies win over self-heal; another ally must be clearly closer to steal the healer.
                if (healsSelf || bestSqr <= currentSqr * SwitchCloserRatio)
                    healer.ReplaceHealTargetId(bestId);
            }
        }

        public static bool IsValidHealTarget(GameEntity target, GameEntity healer)
        {
            if (target == null
                || target.isDead
                || !target.isUnit
                || !target.hasTeam
                || target.team.Value != healer.team.Value
                || !target.hasCurrentCell
                || !target.hasCurrentHealth
                || !target.hasMaxHealth
                || target.currentHealth.Value <= 0
                || target.currentHealth.Value >= target.maxHealth.Value)
                return false;

            return target != healer || healer.isSelfHeal;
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
