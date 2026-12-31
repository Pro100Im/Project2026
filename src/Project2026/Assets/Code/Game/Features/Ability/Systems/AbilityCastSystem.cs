using Code.Game.Features.Audio;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Code.Game.StaticData.Property;
using Entitas;
using System.Collections.Generic;
using Unity.Collections;

namespace Code.Game.Features.Ability.Systems
{
    public class AbilityCastSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _casts;
        private readonly IGroup<GameEntity> _maps;

        private readonly List<GameEntity> _castsBuffer = new(8);
        private readonly List<GameEntity> _targetsBuffer = new(LevelBuffers.DefaultCapacity);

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
                .NoneOf(
                    GameMatcher.Destructed,
                    GameMatcher.AbilityDelay));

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
                // A delayed spell has made its cast sound at the start of the delay.
                AudioRequests.Play(cast.hasAbilityDelayState ? SoundId.Explosion : SoundId.AbilityCast);

                // The cast of a chain lives on until the chain ends (AbilityChainSystem).
                if (cast.hasAbilityChain && _targetsBuffer.Count > 0)
                    StartChain(cast, _targetsBuffer[0]);
                else
                    cast.isDestructed = true;
            }
        }

        private void ApplyAbility(GameEntity cast, GameEntity map)
        {
            var arena = map.arena.Value;
            var center = cast.targetPoint.Value;
            var physicalRadius = cast.abilityRadius.Value * TargetService.CellSize;
            var targets = LevelBuffers.Fit(_targetsBuffer, arena);

            AbilityTargetHelper.CollectTargets(cast, arena, center, physicalRadius, targets);

            // A strike lands on its unit; with nobody in the radius it hits the ground at the point of the cast.
            var effectPoint = cast.isAbilitySingleTarget && targets.Count > 0
                ? GetEffectPoint(cast, targets[0])
                : center;

            // The burst over the spell area; its view scales itself to AreaRadius.
            if (cast.hasAbilityCastEffect)
                AbilityHitHelper.SpawnEffect(cast.abilityCastEffect.Value, effectPoint, physicalRadius);

            for (var i = 0; i < targets.Count; i++)
                AbilityHitHelper.Hit(cast, targets[i]);
        }

        // Lightning strikes the ground under the unit; the puff of Polymorph covers the place where the pig appears,
        // which is lower than the middle of a tall unit.
        private static UnityEngine.Vector2 GetEffectPoint(GameEntity cast, GameEntity target)
        {
            var point = AbilityTargetHelper.GetFeet(target);
            var look = cast.hasPolymorphEffect ? cast.polymorphEffect.Value.GetProperty<PolymorphLookProperty>() : null;

            if (look != null)
                point.y += look.BoundsScale.y * 0.5f;

            return point;
        }

        private static void StartChain(GameEntity cast, GameEntity target)
        {
            var hitIds = new FixedList64Bytes<int>();
            hitIds.Add(target.id.Value);

            cast.isAbilityCastRequest = false;
            cast.AddAbilityChainState(0f, target.id.Value, AbilityTargetHelper.GetBodyCenter(target), hitIds);
        }
    }
}
