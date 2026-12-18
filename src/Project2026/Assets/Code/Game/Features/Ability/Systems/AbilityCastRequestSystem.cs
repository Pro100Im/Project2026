using Code.Game.Features.Exchequer;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Ability.Systems
{
    public class AbilityCastRequestSystem : IExecuteSystem
    {
        private readonly IGroup<InputEntity> _castIntents;
        private readonly IGroup<GameEntity> _targeting;
        private readonly IGroup<MetaEntity> _exchequer;

        private readonly List<InputEntity> _castBuffer = new(4);
        private readonly List<GameEntity> _targetingBuffer = new(2);

        public AbilityCastRequestSystem()
        {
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
                    GameMatcher.FreezeEffect,
                    GameMatcher.Team,
                    GameMatcher.Id)
                .NoneOf(GameMatcher.Destructed));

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

                entity.isAbilityTargeting = false;
                entity.isAbilityRangeShowed = false;

                // Mana may have gone below the price while aiming: the cast is called off.
                var price = entity.hasAbilityManaPrice ? entity.abilityManaPrice.Value : 0;

                if (!exchequer.TrySpendMana(price))
                {
                    entity.isDestructed = true;
                    continue;
                }

                entity.AddTargetPoint(targetPoint);
                entity.isAbilityCastRequest = true;
            }
        }
    }
}
