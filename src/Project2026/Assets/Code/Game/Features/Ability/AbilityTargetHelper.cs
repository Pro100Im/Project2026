using Code.Game.Common.Entity;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using UnityEngine;

namespace Code.Game.Features.Ability
{
    /// <summary>Who a spell can hit; shared by the cast and the aiming marker, so the mark is always on the unit that gets hit.</summary>
    public static class AbilityTargetHelper
    {
        private const float SameDistance = 0.0001f;
        private const float Far = 100f;

        public static bool IsValidTarget(GameEntity target, Team casterTeam, AbilityTargetType filter) =>
            target != null
            && !target.isDead
            && target.isUnit
            && target.hasTeam
            && target.hasWoldPos
            && MatchesFilter(casterTeam, target.team.Value, filter);

        /// <summary>
        /// The unit whose body is closest to the center within the radius (world units), or null. When the center is on
        /// several bodies at once, the one with the closer position wins.
        /// </summary>
        public static GameEntity FindClosest(LevelArena arena, Team casterTeam, AbilityTargetType filter, Vector2 center, float worldRadius)
        {
            // Units are registered by cell footprint while their sprite position is offset from it,
            // so the search box is padded by a couple of cells.
            var searchRange = worldRadius + arena.CellSize * 2f;

            var candidates = arena.Query(
                center.x - searchRange,
                center.y - searchRange,
                center.x + searchRange,
                center.y + searchRange);

            GameEntity best = null;
            var bestSqr = worldRadius * worldRadius;
            var bestPositionSqr = float.MaxValue;

            for (var i = 0; i < candidates; i++)
            {
                var target = GetGameEntityById.Get(arena.QueryResults[i]);

                if (!IsValidTarget(target, casterTeam, filter))
                    continue;

                var sqr = (TargetService.GetImpactPoint(target, arena, center) - center).sqrMagnitude;

                if (sqr > bestSqr + (best == null ? 0f : SameDistance))
                    continue;

                var positionSqr = ((Vector2)target.woldPos.Value - center).sqrMagnitude;

                if (best != null && sqr > bestSqr - SameDistance && positionSqr >= bestPositionSqr)
                    continue;

                best = target;
                bestSqr = sqr;
                bestPositionSqr = positionSqr;
            }

            return best;
        }

        /// <summary>The bottom of the unit's body, where a strike lands.</summary>
        public static Vector2 GetFeet(GameEntity target)
        {
            var position = (Vector2)target.woldPos.Value;

            return TargetService.GetClosestPoint(target, new Vector2(position.x, position.y - Far));
        }

        private static bool MatchesFilter(Team casterTeam, Team targetTeam, AbilityTargetType filter)
        {
            if (casterTeam == Team.None || targetTeam == Team.None)
                return false;

            return filter switch
            {
                AbilityTargetType.Enemies => casterTeam != targetTeam,
                AbilityTargetType.Allies => casterTeam == targetTeam,
                AbilityTargetType.All => true,
                _ => false
            };
        }
    }
}
