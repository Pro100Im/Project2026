using Code.Game.Features.Research;
using Code.Game.StaticData.Configs;
using Code.Infrastructure.Persistence;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Ability.Systems
{
    // Fills the battle's ability slots from the saved loadout; an ability whose research is not owned leaves its slot empty.
    // Writes only when something changed.
    public class ResolveAbilitySlotLoadoutSystem : IExecuteSystem
    {
        private readonly IUserProgressService _progress;
        private readonly AbilityRoster _roster;
        private readonly IGroup<GameEntity> _slots;
        private readonly IGroup<GameEntity> _nodes;
        private readonly List<GameEntity> _slotsBuffer = new(4);
        private readonly List<GameEntity> _nodesBuffer = new(8);

        public ResolveAbilitySlotLoadoutSystem(IUserProgressService progress, AbilityRoster roster)
        {
            _progress = progress;
            _roster = roster;

            var game = Contexts.sharedInstance.game;
            _slots = game.GetGroup(GameMatcher.AbilitySlot);
            _nodes = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.ResearchNode,
                    GameMatcher.ResearchLevel,
                    GameMatcher.ResearchAbilityUnlock));
        }

        public void Execute()
        {
            if (_roster == null)
                return;

            var slots = _slots.GetEntities(_slotsBuffer);
            var nodes = _nodes.GetEntities(_nodesBuffer);

            for (var i = 0; i < slots.Count; i++)
                Apply(slots[i], nodes);
        }

        private void Apply(GameEntity slot, List<GameEntity> nodes)
        {
            if (!_progress.TryGetAbilitySlot(slot.abilitySlot.Value, out var kind)
                || !_roster.TryGet(kind, out var ability)
                || !AbilityUnlockQuery.IsReady(kind, nodes))
            {
                Clear(slot);
                return;
            }

            SetConfig(slot, ability.Config);
            SetIcon(slot, ability.Icon);
            SetPrice(slot, ability.ManaPrice);
            slot.isAbilitySlotAvailable = true;
        }

        private static void Clear(GameEntity slot)
        {
            if (slot.hasAbilitySlotConfig)
                slot.RemoveAbilitySlotConfig();

            if (slot.hasAbilityIcon)
                slot.RemoveAbilityIcon();

            if (slot.hasAbilityManaPrice)
                slot.RemoveAbilityManaPrice();

            slot.isAbilitySlotAvailable = false;
        }

        private static void SetConfig(GameEntity slot, EntityConfig config)
        {
            if (slot.hasAbilitySlotConfig && slot.abilitySlotConfig.Value == config)
                return;

            slot.ReplaceAbilitySlotConfig(config);
        }

        private static void SetPrice(GameEntity slot, int price)
        {
            if (slot.hasAbilityManaPrice && slot.abilityManaPrice.Value == price)
                return;

            slot.ReplaceAbilityManaPrice(price);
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
