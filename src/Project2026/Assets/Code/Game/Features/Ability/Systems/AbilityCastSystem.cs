using Code.Game.Features.Audio;
using Code.Game.Common.Entity;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Ability.Systems
{
    public class AbilityCastSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _casts;
        private readonly IGroup<GameEntity> _maps;

        private readonly List<GameEntity> _castsBuffer = new(8);

        public AbilityCastSystem()
        {
            var gameContext = Contexts.sharedInstance.game;

            _casts = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.AbilityCastRequest,
                    GameMatcher.AbilityRadius,
                    GameMatcher.AbilityTargetFilter,
                    GameMatcher.TargetPoint,
                    GameMatcher.Team,
                    GameMatcher.Id)
                .NoneOf(GameMatcher.Destructed));

            _maps = gameContext.GetGroup(GameMatcher
                .AllOf(GameMatcher.Arena));
        }

        public void Execute()
        {
            var map = _maps.GetSingleEntity();

            if (map == null)
                return;

            var casts = _casts.GetEntities(_castsBuffer);

            for (var i = 0; i < casts.Count; i++)
            {
                var cast = casts[i];

                ApplyAbility(cast, map);
                AudioRequests.Play(SoundId.AbilityCast);
                cast.isDestructed = true;
            }
        }

        private void ApplyAbility(GameEntity cast, GameEntity map)
        {
            var arena = map.arena.Value;
            var center = cast.targetPoint.Value;
            var physicalRadius = cast.abilityRadius.Value * TargetService.CellSize;

            if (cast.isAbilitySingleTarget)
            {
                StrikeClosest(cast, arena, center, physicalRadius);
                return;
            }

            var sqrRadius = physicalRadius * physicalRadius;

            SpawnCastEffect(cast, center, physicalRadius);

            // Units are registered by cell footprint while their sprite position is offset from it,
            // so the search box is padded by a couple of cells.
            var searchRange = physicalRadius + (arena.CellSize * 2f);

            var candidates = arena.Query(
                center.x - searchRange,
                center.y - searchRange,
                center.x + searchRange,
                center.y + searchRange);

            for (var j = 0; j < candidates; j++)
                TryApplyToTarget(cast, arena.QueryResults[j], sqrRadius);
        }

        // The strike lands on the closest unit; with nobody in the radius it hits the ground at the point of the cast.
        private static void StrikeClosest(GameEntity cast, LevelArena arena, Vector2 center, float physicalRadius)
        {
            var target = AbilityTargetHelper.FindClosest(
                arena, cast.team.Value, cast.abilityTargetFilter.Value, center, physicalRadius);

            SpawnCastEffect(cast, target != null ? AbilityTargetHelper.GetFeet(target) : center, physicalRadius);

            if (target == null)
                return;

            if (cast.hasLightningDamage)
                RequestDamage(cast, target);

            RequestEffectCheck(cast, target);
        }

        private static void RequestDamage(GameEntity cast, GameEntity target)
        {
            var damage = CreateGameEntity.Empty();

            damage.AddOwnerId(cast.id.Value);
            damage.AddTargetId(target.id.Value);
            damage.AddTargetPoint(target.woldPos.Value);
            damage.AddTotalDamage(0);
            damage.isDamageRequest = true;
        }

        // The burst over the spell area; its view scales itself to AreaRadius.
        private static void SpawnCastEffect(GameEntity cast, Vector3 center, float physicalRadius)
        {
            if (!cast.hasAbilityCastEffect || cast.abilityCastEffect.Value == null)
                return;

            var effect = CreateGameEntity.Empty();

            effect.AddSpawnPosition(center);
            effect.AddAreaRadius(physicalRadius);

            foreach (var property in cast.abilityCastEffect.Value.Properties)
                property.Apply(effect);
        }

        private void TryApplyToTarget(GameEntity cast, int targetId, float sqrRadius)
        {
            var target = GetGameEntityById.Get(targetId);

            if (!AbilityTargetHelper.IsValidTarget(target, cast.team.Value, cast.abilityTargetFilter.Value))
                return;

            if ((target.woldPos.Value - (Vector3)cast.targetPoint.Value).sqrMagnitude > sqrRadius)
                return;

            RequestEffectCheck(cast, target);
        }

        private static void RequestEffectCheck(GameEntity cast, GameEntity target)
        {
            var request = CreateGameEntity.Empty();

            request.AddOwnerId(cast.id.Value);
            request.AddTargetId(target.id.Value);
            request.AddTargetPoint(target.woldPos.Value);
            request.isEffectCheckRequest = true;
        }
    }
}
