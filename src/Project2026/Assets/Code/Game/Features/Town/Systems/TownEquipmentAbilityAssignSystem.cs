using Code.Game.Features.Research;
using Code.Game.StaticData.Configs;
using Code.Infrastructure.Persistence;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    public class TownEquipmentAbilityAssignSystem : ReactiveSystem<InputEntity>
    {
        private readonly IUserProgressService _progress;
        private readonly AbilityRoster _roster;
        private readonly IGroup<TownEntity> _menus;
        private readonly IGroup<TownEntity> _nodes;
        private readonly List<TownEntity> _nodesBuffer = new(8);

        public TownEquipmentAbilityAssignSystem(IUserProgressService progress, AbilityRoster roster) : base(Contexts.sharedInstance.input)
        {
            _progress = progress;
            _roster = roster;

            var town = Contexts.sharedInstance.town;
            _menus = town.GetGroup(TownMatcher.TownEquipmentMenu);
            _nodes = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.ResearchNode,
                    TownMatcher.ResearchLevel,
                    TownMatcher.ResearchAbilityUnlock));
        }

        protected override ICollector<InputEntity> GetTrigger(IContext<InputEntity> context) =>
            context.CreateCollector(
                InputMatcher.TownEquipmentAbilityAssignRequested.Added(),
                InputMatcher.TownEquipmentAbilityClearRequested.Added());

        protected override bool Filter(InputEntity entity) =>
            entity.hasTownEquipmentAbilityAssignRequested || entity.hasTownEquipmentAbilityClearRequested;

        protected override void Execute(List<InputEntity> entities)
        {
            for (var i = 0; i < entities.Count; i++)
            {
                var request = entities[i];
                var done = false;

                if (request.hasTownEquipmentAbilityClearRequested)
                    done = Clear(request.townEquipmentAbilityClearRequested.Slot);
                else if (request.hasTownEquipmentAbilityAssignRequested)
                    done = Assign(request.townEquipmentAbilityAssignRequested.Slot, request.townEquipmentAbilityAssignRequested.Kind);

                if (done)
                    ClosePicker();

                if (request.hasTownEquipmentAbilityAssignRequested)
                    request.RemoveTownEquipmentAbilityAssignRequested();

                if (request.hasTownEquipmentAbilityClearRequested)
                    request.RemoveTownEquipmentAbilityClearRequested();

                request.isDestructed = true;
            }
        }

        private bool Assign(int slot, AbilityKind kind)
        {
            if (_roster == null)
                return false;

            if (slot < 0 || slot >= AbilityRoster.SlotCount)
                return false;

            if (!_roster.TryGet(kind, out _))
                return false;

            if (!AbilityUnlockQuery.IsReady(kind, _nodes.GetEntities(_nodesBuffer)))
                return false;

            var hadPrevious = _progress.TryGetAbilitySlot(slot, out var previous);

            // The ability already sits in another slot: the two slots trade places.
            for (var i = 0; i < AbilityRoster.SlotCount; i++)
            {
                if (i == slot || !_progress.TryGetAbilitySlot(i, out var other) || other != kind)
                    continue;

                if (hadPrevious)
                    _progress.SetAbilitySlot(i, previous);
                else
                    _progress.ClearAbilitySlot(i);
            }

            _progress.SetAbilitySlot(slot, kind);
            return true;
        }

        private bool Clear(int slot)
        {
            if (slot < 0 || slot >= AbilityRoster.SlotCount)
                return false;

            _progress.ClearAbilitySlot(slot);
            return true;
        }

        private void ClosePicker()
        {
            var menu = _menus.GetSingleEntity();

            if (menu != null && menu.hasTownEquipmentSelectedSlot)
                menu.RemoveTownEquipmentSelectedSlot();
        }
    }
}
