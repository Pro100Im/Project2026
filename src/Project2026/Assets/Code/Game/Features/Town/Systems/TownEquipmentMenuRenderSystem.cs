using Code.Game.Features.Research;
using Code.Game.StaticData.Configs;
using Code.Infrastructure.Persistence;
using Code.Meta.Features.Town;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    public class TownEquipmentMenuRenderSystem : IExecuteSystem
    {
        private const string EmptyTitle = "Empty";
        private const string UnitPickerTitle = "Select unit";
        private const string AbilityPickerTitle = "Select magic";

        private readonly IUserProgressService _progress;
        private readonly UnitRoster _units;
        private readonly AbilityRoster _abilities;
        private readonly IGroup<TownEntity> _menus;
        private readonly IGroup<TownEntity> _nodes;
        private readonly IGroup<TownEntity> _buildings;
        private readonly IGroup<TownEntity> _abilityNodes;
        private readonly List<TownEntity> _nodesBuffer = new(32);
        private readonly List<TownEntity> _abilityNodesBuffer = new(8);
        private readonly List<TownEntity> _buildingsBuffer = new(16);
        private readonly List<TownEquipmentMenu.EquipmentChoice> _choices = new(8);

        public TownEquipmentMenuRenderSystem(IUserProgressService progress, UnitRoster units, AbilityRoster abilities)
        {
            _progress = progress;
            _units = units;
            _abilities = abilities;

            var town = Contexts.sharedInstance.town;
            _menus = town.GetGroup(TownMatcher.TownEquipmentMenu);
            _nodes = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.ResearchNode,
                    TownMatcher.ResearchLevel,
                    TownMatcher.ResearchUnitSlotUnlock));
            _buildings = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBuilding,
                    TownMatcher.TownBuildingType,
                    TownMatcher.TownBuildingLevel));
            _abilityNodes = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.ResearchNode,
                    TownMatcher.ResearchLevel,
                    TownMatcher.ResearchAbilityUnlock));
        }

        public void Execute()
        {
            var menuEntity = _menus.GetSingleEntity();

            if (menuEntity == null || !menuEntity.isTownEquipmentMenuOpened || !menuEntity.hasTownEquipmentMenu)
                return;

            if (_units == null || _abilities == null)
                return;

            var menu = menuEntity.townEquipmentMenu.Value;
            var nodes = _nodes.GetEntities(_nodesBuffer);
            var buildings = _buildings.GetEntities(_buildingsBuffer);

            RenderUnitSlots(menu, nodes, buildings);
            var abilityNodes = _abilityNodes.GetEntities(_abilityNodesBuffer);
            RenderAbilitySlots(menu, abilityNodes);

            if (!menuEntity.hasTownEquipmentSelectedSlot)
            {
                menu.SetSelection(false, default, -1);
                return;
            }

            var selected = menuEntity.townEquipmentSelectedSlot;

            if (selected.Section == EquipmentSection.Units)
                RenderUnitPicker(menu, nodes, buildings);
            else
                RenderAbilityPicker(menu, abilityNodes);

            menu.SetSelection(true, selected.Section, selected.Slot);
        }

        private void RenderUnitSlots(TownEquipmentMenu menu, List<TownEntity> nodes, List<TownEntity> buildings)
        {
            for (var i = 0; i < UnitRoster.SlotCount; i++)
            {
                if (_progress.TryGetUnitSlot(i, out var kind)
                    && _units.TryGet(kind, out var entry)
                    && UnitSlotUnlockQuery.IsReady(kind, nodes, buildings))
                {
                    menu.SetUnitSlot(i, entry.Icon, entry.Title, true);
                    continue;
                }

                menu.SetUnitSlot(i, null, EmptyTitle, false);
            }
        }

        private void RenderAbilitySlots(TownEquipmentMenu menu, List<TownEntity> nodes)
        {
            for (var i = 0; i < AbilityRoster.SlotCount; i++)
            {
                if (_progress.TryGetAbilitySlot(i, out var kind)
                    && _abilities.TryGet(kind, out var entry)
                    && AbilityUnlockQuery.IsReady(kind, nodes))
                {
                    menu.SetAbilitySlot(i, entry.Icon, entry.Title, true);
                    continue;
                }

                menu.SetAbilitySlot(i, null, EmptyTitle, false);
            }
        }

        private void RenderUnitPicker(TownEquipmentMenu menu, List<TownEntity> nodes, List<TownEntity> buildings)
        {
            _choices.Clear();

            for (var i = 0; i < _units.Count; i++)
            {
                var entry = _units.Get(i);

                if (entry == null || entry.Config == null || !UnitSlotUnlockQuery.IsReady(entry.Kind, nodes, buildings))
                    continue;

                _choices.Add(new TownEquipmentMenu.EquipmentChoice((int)entry.Kind, entry.Icon, entry.Title));
            }

            menu.SetPicker(EquipmentSection.Units, UnitPickerTitle, EmptyTitle, _choices);
        }

        private void RenderAbilityPicker(TownEquipmentMenu menu, List<TownEntity> nodes)
        {
            _choices.Clear();

            for (var i = 0; i < _abilities.Count; i++)
            {
                var entry = _abilities.Get(i);

                if (entry == null || entry.Config == null || !AbilityUnlockQuery.IsReady(entry.Kind, nodes))
                    continue;

                _choices.Add(new TownEquipmentMenu.EquipmentChoice((int)entry.Kind, entry.Icon, entry.Title));
            }

            menu.SetPicker(EquipmentSection.Abilities, AbilityPickerTitle, EmptyTitle, _choices);
        }
    }
}
