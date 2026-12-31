using Code.Game.Features.Barrier;
using Code.Game.Features.Cooldown;
using Code.Game.Features.Exchequer;
using Code.Game.Features.Level;
using Code.Game.Features.Target.Services;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Ability.Systems
{
    public class AbilityCastRequestSystem : IExecuteSystem
    {
        private readonly AbilityRoster _roster;
        private readonly IGroup<InputEntity> _castIntents;
        private readonly IGroup<GameEntity> _targeting;
        private readonly IGroup<GameEntity> _slots;
        private readonly IGroup<GameEntity> _maps;
        private readonly IGroup<MetaEntity> _exchequer;

        private readonly List<InputEntity> _castBuffer = new(4);
        private readonly List<GameEntity> _targetingBuffer = new(2);
        private readonly List<GameEntity> _slotsBuffer = new(4);
        private readonly List<GameEntity> _targetsBuffer = new(LevelBuffers.DefaultCapacity);

        public AbilityCastRequestSystem(AbilityRoster roster)
        {
            _roster = roster;

            _castIntents = Contexts.sharedInstance.input.GetGroup(InputMatcher
                .AllOf(
                    InputMatcher.AbilityCastIntent,
                    InputMatcher.WorldPointerInput)
                .NoneOf(InputMatcher.Destructed));

            _targeting = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.AbilityTargeting,
                    GameMatcher.AbilityRadius,
                    GameMatcher.AbilityTargetFilter,
                    GameMatcher.Team,
                    GameMatcher.Id)
                .NoneOf(GameMatcher.Destructed));

            _slots = Contexts.sharedInstance.game.GetGroup(GameMatcher.AbilitySlot);

            _maps = Contexts.sharedInstance.game.GetGroup(GameMatcher.Arena);

            _exchequer = Contexts.sharedInstance.meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.GameExchequer,
                    MetaMatcher.ExchequerManaCapacity));
        }

        public void Execute()
        {
            var casts = _castIntents.GetEntities(_castBuffer);

            if (casts.Count == 0)
                return;

            var targeting = _targeting.GetEntities(_targetingBuffer);
            var targetPoint = casts[0].worldPointerInput.Value;
            var exchequer = _exchequer.GetSingleEntity();

            for (var i = 0; i < targeting.Count; i++)
            {
                var entity = targeting[i];

                // No room for the wall at this point: nothing is spent and the aiming goes on.
                if (entity.hasAbilityBarrier && !CanPlaceBarrier(targetPoint))
                    continue;

                // Nobody to turn into a pig or nobody burning here: the same.
                if ((entity.hasPolymorphEffect || entity.hasAbilityIgnite) && !HasTarget(entity, targetPoint))
                    continue;

                entity.isAbilityTargeting = false;
                entity.isAbilityRangeShowed = false;

                // Mana may have gone below the price while aiming: the cast is called off.
                var price = entity.hasAbilityManaPrice ? entity.abilityManaPrice.Value : 0;

                if (!exchequer.TrySpendMana(price))
                {
                    entity.isDestructed = true;
                    continue;
                }

                if (entity.hasAbilitySelectSlot)
                    StartCooldown(entity.abilitySelectSlot.Value);

                entity.AddTargetPoint(targetPoint);
                entity.isAbilityCastRequest = true;
            }
        }

        private bool CanPlaceBarrier(UnityEngine.Vector2 point)
        {
            var map = _maps.GetSingleEntity();

            return map != null && BarrierLine.CanPlace(map.arena.Value, point);
        }

        private bool HasTarget(GameEntity ability, UnityEngine.Vector2 point)
        {
            var map = _maps.GetSingleEntity();

            if (map == null)
                return false;

            var radius = ability.abilityRadius.Value * TargetService.CellSize;
            AbilityTargetHelper.CollectTargets(ability, map.arena.Value, point, radius, _targetsBuffer);

            return _targetsBuffer.Count > 0;
        }

        // Only the slot the spell was picked from recharges.
        private void StartCooldown(int index)
        {
            var slots = _slots.GetEntities(_slotsBuffer);

            for (var i = 0; i < slots.Count; i++)
            {
                if (slots[i].abilitySlot.Value != index)
                    continue;

                slots[i].ReplaceCooldown(_roster.SlotCooldown);
                return;
            }
        }
    }
}
