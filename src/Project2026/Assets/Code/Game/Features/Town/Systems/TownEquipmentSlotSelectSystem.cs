using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    // Clicking a slot opens the picker for it; clicking the same slot again closes the picker.
    public class TownEquipmentSlotSelectSystem : ReactiveSystem<InputEntity>
    {
        private readonly IGroup<TownEntity> _menus;

        public TownEquipmentSlotSelectSystem() : base(Contexts.sharedInstance.input)
        {
            _menus = Contexts.sharedInstance.town.GetGroup(TownMatcher.TownEquipmentMenu);
        }

        protected override ICollector<InputEntity> GetTrigger(IContext<InputEntity> context) =>
            context.CreateCollector(InputMatcher.TownEquipmentSlotSelectRequested.Added());

        protected override bool Filter(InputEntity entity) => entity.hasTownEquipmentSlotSelectRequested;

        protected override void Execute(List<InputEntity> entities)
        {
            var menu = _menus.GetSingleEntity();

            for (var i = 0; i < entities.Count; i++)
            {
                var request = entities[i];

                if (menu != null && menu.isTownEquipmentMenuOpened)
                    Select(menu, request.townEquipmentSlotSelectRequested.Section, request.townEquipmentSlotSelectRequested.Slot);

                request.RemoveTownEquipmentSlotSelectRequested();
                request.isDestructed = true;
            }
        }

        private static void Select(TownEntity menu, EquipmentSection section, int slot)
        {
            if (!menu.hasTownEquipmentSelectedSlot)
            {
                menu.AddTownEquipmentSelectedSlot(section, slot);
                return;
            }

            var selected = menu.townEquipmentSelectedSlot;

            if (selected.Section == section && selected.Slot == slot)
                menu.RemoveTownEquipmentSelectedSlot();
            else
                menu.ReplaceTownEquipmentSelectedSlot(section, slot);
        }
    }
}
