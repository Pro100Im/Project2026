using Code.Game.Common.Entity;
using Code.Game.Features.Exchequer;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Ability.Systems
{
    public class AbilitySelectSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _requests;
        private readonly IGroup<GameEntity> _targeting;
        private readonly IGroup<MetaEntity> _exchequer;

        private readonly List<GameEntity> _requestsBuffer = new(8);
        private readonly List<GameEntity> _targetingBuffer = new(2);

        public AbilitySelectSystem()
        {
            var gameContext = Contexts.sharedInstance.game;

            _requests = gameContext.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.AbilitySelectRequest,
                    GameMatcher.EntityConfig)
                .NoneOf(GameMatcher.Destructed));

            _targeting = gameContext.GetGroup(GameMatcher
                .AllOf(GameMatcher.AbilityTargeting)
                .NoneOf(GameMatcher.Destructed));

            _exchequer = Contexts.sharedInstance.meta.GetGroup(MetaMatcher
                .AllOf(
                    MetaMatcher.GameExchequer,
                    MetaMatcher.ExchequerManaCapacity));
        }

        public void Execute()
        {
            var requests = _requests.GetEntities(_requestsBuffer);

            for (var i = 0; i < requests.Count; i++)
            {
                var request = requests[i];
                var targeting = _targeting.GetEntities(_targetingBuffer);

                if (targeting.Count > 0)
                {
                    for (var j = 0; j < targeting.Count; j++)
                    {
                        var entity = targeting[j];

                        entity.isAbilityTargeting = false;
                        entity.isAbilityRangeShowed = false;
                        entity.isDestructed = true;
                    }
                }
                else if (_exchequer.GetSingleEntity().CanAffordMana(GetPrice(request)))
                {
                    // Mana is charged on cast (AbilityCastRequestSystem), not on select.
                    CreateTargetingEntity(request);
                }

                request.isDestructed = true;
            }
        }

        private static void CreateTargetingEntity(GameEntity request)
        {
            var entity = CreateGameEntity.Empty();

            foreach (var property in request.entityConfig.Value.Properties)
                property.Apply(entity);

            entity.ReplaceAbilityManaPrice(GetPrice(request));

            // The slot it was picked from, so the HUD can mark that slot while aiming.
            if (request.hasAbilitySelectSlot)
                entity.ReplaceAbilitySelectSlot(request.abilitySelectSlot.Value);

            entity.isAbilityTargeting = true;
        }

        private static int GetPrice(GameEntity entity) =>
            entity.hasAbilityManaPrice ? entity.abilityManaPrice.Value : 0;
    }
}
