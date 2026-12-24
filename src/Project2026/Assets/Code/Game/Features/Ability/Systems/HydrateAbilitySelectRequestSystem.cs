using Code.Game.Features.Cooldown;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Ability.Systems
{
    // A select request names a slot; this gives it the config equipped there, or drops it if the slot is empty or recharging.
    public class HydrateAbilitySelectRequestSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _requests;
        private readonly IGroup<GameEntity> _slots;
        private readonly List<GameEntity> _requestsBuffer = new(8);
        private readonly List<GameEntity> _slotsBuffer = new(4);

        public HydrateAbilitySelectRequestSystem()
        {
            var game = Contexts.sharedInstance.game;
            _requests = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.AbilitySelectRequest,
                    GameMatcher.AbilitySelectSlot)
                .NoneOf(
                    GameMatcher.EntityConfig,
                    GameMatcher.Destructed));
            _slots = game.GetGroup(GameMatcher.AbilitySlot);
        }

        public void Execute()
        {
            var requests = _requests.GetEntities(_requestsBuffer);

            for (var i = 0; i < requests.Count; i++)
            {
                var request = requests[i];
                var slot = FindSlot(request.abilitySelectSlot.Value);

                if (slot == null || !slot.isAbilitySlotAvailable || !slot.hasAbilitySlotConfig || slot.abilitySlotConfig.Value == null
                    || slot.IsOnCooldown())
                {
                    request.isDestructed = true;
                    continue;
                }

                request.AddEntityConfig(slot.abilitySlotConfig.Value);
                request.ReplaceAbilityManaPrice(slot.hasAbilityManaPrice ? slot.abilityManaPrice.Value : 0);
            }
        }

        private GameEntity FindSlot(int index)
        {
            var slots = _slots.GetEntities(_slotsBuffer);

            for (var i = 0; i < slots.Count; i++)
            {
                if (slots[i].abilitySlot.Value == index)
                    return slots[i];
            }

            return null;
        }
    }
}
