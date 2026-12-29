using Code.Game.Common.Entity;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Code.Game.Features.Tower;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Attack
{
    /// <summary>What every area attack (an exploding projectile, a freezing beam) shares.</summary>
    public static class AreaHitHelper
    {
        // The area radius research of the attacking tower's kind; it counts for every level of the tower.
        public static float RadiusScale(GameEntity attacker, List<GameEntity> options)
        {
            var bonus = attacker != null && attacker.isTower ? TowerPrice.Bonus(attacker, options) : null;

            return bonus == null ? 1f : 1f + bonus.AreaRadius;
        }

        /// <summary>Fills <paramref name="hits"/> with the enemies of the team whose impact point is in the circle (world units).</summary>
        public static void Collect(LevelArena arena, Team team, int ownerId, Vector2 center, float worldRadius, List<AreaHit> hits)
        {
            hits.Clear();

            var sqrRadius = worldRadius * worldRadius;

            // Units are registered by cell footprint while their sprite position is offset from it,
            // so the search box is padded by a couple of cells.
            var searchRange = worldRadius + arena.CellSize * 2f;

            var candidates = arena.Query(
                center.x - searchRange,
                center.y - searchRange,
                center.x + searchRange,
                center.y + searchRange);

            for (var i = 0; i < candidates; i++)
            {
                var unitId = arena.QueryResults[i];

                if (unitId == ownerId)
                    continue;

                var other = GetGameEntityById.Get(unitId);

                if (!IsFoe(other, team))
                    continue;

                // Same impact-point metric as projectile aim, so a direct hit on the target is distance 0.
                var point = TargetService.GetImpactPoint(other, arena, center);

                if ((point - center).sqrMagnitude <= sqrRadius)
                    hits.Add(new AreaHit(unitId, point));
            }
        }

        /// <summary>Fills <paramref name="hits"/> with the enemies of the team the segment touches, or passes by within <paramref name="halfWidth"/>.</summary>
        public static void CollectLine(LevelArena arena, Team team, int ownerId, Vector2 from, Vector2 to, float halfWidth, List<AreaHit> hits)
        {
            hits.Clear();

            var pad = halfWidth + arena.CellSize * 2f;

            var candidates = arena.Query(
                Mathf.Min(from.x, to.x) - pad,
                Mathf.Min(from.y, to.y) - pad,
                Mathf.Max(from.x, to.x) + pad,
                Mathf.Max(from.y, to.y) + pad);

            for (var i = 0; i < candidates; i++)
            {
                var unitId = arena.QueryResults[i];

                if (unitId == ownerId)
                    continue;

                var other = GetGameEntityById.Get(unitId);

                if (!IsFoe(other, team) || !other.hasWoldPos)
                    continue;

                // The part of the body closest to the line, so a large enemy is hit when the ray only grazes it.
                var point = TargetService.GetImpactPoint(other, arena, ClosestOnSegment(from, to, other.woldPos.Value));

                if ((point - ClosestOnSegment(from, to, point)).sqrMagnitude <= halfWidth * halfWidth)
                    hits.Add(new AreaHit(unitId, point));
            }
        }

        private static bool IsFoe(GameEntity other, Team team) =>
            other != null && !other.isDead && other.hasTeam && other.team.Value != team && other.hasCurrentCell;

        private static Vector2 ClosestOnSegment(Vector2 from, Vector2 to, Vector2 point)
        {
            var line = to - from;
            var length = line.sqrMagnitude;

            return length < 1e-6f ? from : from + (line * Mathf.Clamp01(Vector2.Dot(point - from, line) / length));
        }

        /// <summary>The hit effect of the attacker, drawn over the whole area.</summary>
        public static void CreateImpactEffect(int ownerId, Vector2 center, float worldRadius)
        {
            var effect = CreateGameEntity.Empty();

            effect.AddOwnerId(ownerId);
            effect.AddTargetPoint(center);
            effect.AddAreaRadius(worldRadius);
            effect.isDamageEffectRequest = true;
            effect.isDestructed = true;
        }

        /// <summary>Asks for the debuffs the source (a projectile or a beam) carries.</summary>
        public static void CreateEffectCheck(int sourceId, int targetId, Vector2 point)
        {
            var request = CreateGameEntity.Empty();

            request.AddOwnerId(sourceId);
            request.AddTargetId(targetId);
            request.AddTargetPoint(point);
            request.isEffectCheckRequest = true;
        }
    }

    public readonly struct AreaHit
    {
        public readonly int UnitId;
        public readonly Vector2 Point;

        public AreaHit(int unitId, Vector2 point)
        {
            UnitId = unitId;
            Point = point;
        }
    }
}
