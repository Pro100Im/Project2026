using Code.Game.Common.Entity;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using System.Collections.Generic;
using Unity.Collections;
using UnityEngine;

namespace Code.Game.Features.Ability
{
    /// <summary>Who a spell can hit; shared by the cast and the aiming marker, so the units lit up are always the units that get hit.</summary>
    public static class AbilityTargetHelper
    {
        private const float SameDistance = 0.0001f;
        private const float Far = 100f;

        /// <summary>Bosses cannot be turned into a pig, and a unit that does not fight (a real pig) has nothing to lose.</summary>
        public static bool CanPolymorph(GameEntity target) => !target.isBoss && target.hasRange;

        private static bool IsValidTarget(GameEntity ability, GameEntity target, Team casterTeam, AbilityTargetType filter) =>
            target != null
            && !target.isDead
            && target.isUnit
            && target.hasTeam
            && target.hasWoldPos
            && MatchesFilter(casterTeam, target.team.Value, filter)
            && (!ability.hasPolymorphEffect || CanPolymorph(target))
            && (!ability.hasAbilityIgnite || target.isCombustionDebuff);

        /// <summary>
        /// Everyone the spell hits when it is cast at the center (world units): the closest unit for a single target
        /// spell, else every unit whose position is in the circle. Clears <paramref name="results"/> first.
        /// </summary>
        public static void CollectTargets(GameEntity ability, LevelArena arena, Vector2 center, float worldRadius, List<GameEntity> results)
        {
            results.Clear();

            // A wall hits nobody.
            if (!ability.hasTeam || !ability.hasAbilityTargetFilter || ability.hasAbilityBarrier)
                return;

            var team = ability.team.Value;
            var filter = ability.abilityTargetFilter.Value;

            if (ability.isAbilitySingleTarget)
            {
                var closest = FindClosest(ability, arena, team, filter, center, worldRadius, default);

                if (closest != null)
                    results.Add(closest);

                return;
            }

            var candidates = QueryAround(arena, center, worldRadius);
            var sqrRadius = worldRadius * worldRadius;

            for (var i = 0; i < candidates; i++)
            {
                var target = GetGameEntityById.Get(arena.QueryResults[i]);

                if (IsValidTarget(ability, target, team, filter) && ((Vector2)target.woldPos.Value - center).sqrMagnitude <= sqrRadius)
                    results.Add(target);
            }
        }

        /// <summary>The unit a chain jumps to from the point: the closest one within the radius (world units) it has not hit yet, or null.</summary>
        public static GameEntity FindNextInChain(GameEntity ability, LevelArena arena, Vector2 from, float worldRadius, in FixedList64Bytes<int> hitIds) =>
            ability.hasTeam && ability.hasAbilityTargetFilter
                ? FindClosest(ability, arena, ability.team.Value, ability.abilityTargetFilter.Value, from, worldRadius, hitIds)
                : null;

        /// <summary>
        /// The unit whose body is closest to the center within the radius (world units), or null. When the center is on
        /// several bodies at once, the one with the closer position wins. Units from <paramref name="excluded"/> are skipped.
        /// </summary>
        private static GameEntity FindClosest(GameEntity ability, LevelArena arena, Team casterTeam, AbilityTargetType filter, Vector2 center, float worldRadius,
            in FixedList64Bytes<int> excluded)
        {
            var candidates = QueryAround(arena, center, worldRadius);

            GameEntity best = null;
            var bestSqr = worldRadius * worldRadius;
            var bestPositionSqr = float.MaxValue;

            for (var i = 0; i < candidates; i++)
            {
                var target = GetGameEntityById.Get(arena.QueryResults[i]);

                if (!IsValidTarget(ability, target, casterTeam, filter) || Contains(excluded, target.id.Value))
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

        /// <summary>The middle of the unit's body, where the arcs of a chain meet.</summary>
        public static Vector2 GetBodyCenter(GameEntity target)
        {
            var position = (Vector2)target.woldPos.Value;
            var top = TargetService.GetClosestPoint(target, new Vector2(position.x, position.y + Far));

            return (top + GetFeet(target)) * 0.5f;
        }

        private static bool Contains(in FixedList64Bytes<int> ids, int id)
        {
            for (var i = 0; i < ids.Length; i++)
            {
                if (ids[i] == id)
                    return true;
            }

            return false;
        }

        // Units are registered by cell footprint while their sprite position is offset from it,
        // so the search box is padded by a couple of cells.
        private static int QueryAround(LevelArena arena, Vector2 center, float worldRadius)
        {
            var range = worldRadius + arena.CellSize * 2f;

            return arena.Query(center.x - range, center.y - range, center.x + range, center.y + range);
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
