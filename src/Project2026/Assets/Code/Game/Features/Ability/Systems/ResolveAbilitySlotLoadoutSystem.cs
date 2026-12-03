using Code.Game.StaticData.Configs;
using Code.Infrastructure.Persistence;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Ability.Systems
{
    // Fills the battle's ability slots from the saved loadout. Writes only when something changed.
    public class ResolveAbilitySlotLoadoutSystem : IExecuteSystem
    {
        private readonly IUserProgressService _progress;
        private readonly AbilityRoster _roster;
        private readonly IGroup<GameEntity> _slots;
        private readonly List<GameEntity> _slotsBuffer = new(4);

        public ResolveAbilitySlotLoadoutSystem(IUserProgressService progress, AbilityRoster roster)
        {
            _progress = progress;
            _roster = roster;
            _slots = Contexts.sharedInstance.game.GetGroup(GameMatcher.AbilitySlot);
        }

        public void Execute()
        {
            if (_roster == null)
                return;

            var slots = _slots.GetEntities(_slotsBuffer);

            for (var i = 0; i < slots.Count; i++)
                Apply(slots[i]);
        }

        private void Apply(GameEntity slot)
        {
            if (!_progress.TryGetAbilitySlot(slot.abilitySlot.Value, out var kind) || !_roster.TryGet(kind, out var ability))
            {
                Clear(slot);
                return;
            }

            SetConfig(slot, ability.Config);
            SetIcon(slot, ability.Icon);
            slot.isAbilitySlotAvailable = true;
        }

        private static void Clear(GameEntity slot)
        {
            if (slot.hasAbilitySlotConfig)
                slot.RemoveAbilitySlotConfig();

            if (slot.hasAbilityIcon)
                slot.RemoveAbilityIcon();

            slot.isAbilitySlotAvailable = false;
        }

        private static void SetConfig(GameEntity slot, EntityConfig config)
        {
            if (slot.hasAbilitySlotConfig && slot.abilitySlotConfig.Value == config)
                return;

            slot.ReplaceAbilitySlotConfig(config);
        }

        private static void SetIcon(GameEntity slot, Sprite icon)
        {
            if (icon == null)
            {
                if (slot.hasAbilityIcon)
                    slot.RemoveAbilityIcon();

                return;
            }

            if (slot.hasAbilityIcon && slot.abilityIcon.Value == icon)
                return;

            slot.ReplaceAbilityIcon(icon);
        }
    }
}
