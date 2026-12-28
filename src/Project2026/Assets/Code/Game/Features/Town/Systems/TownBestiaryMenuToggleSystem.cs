using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    public class TownBestiaryMenuToggleSystem : ReactiveSystem<InputEntity>
    {
        private readonly IGroup<TownEntity> _menus;
        private readonly IGroup<TownEntity> _buildMenus;
        private readonly IGroup<TownEntity> _researchMenus;
        private readonly IGroup<TownEntity> _equipmentMenus;

        public TownBestiaryMenuToggleSystem() : base(Contexts.sharedInstance.input)
        {
            var town = Contexts.sharedInstance.town;
            _menus = town.GetGroup(TownMatcher.TownBestiaryMenu);
            _buildMenus = town.GetGroup(TownMatcher.TownBuildMenu);
            _researchMenus = town.GetGroup(TownMatcher.TownResearchMenu);
            _equipmentMenus = town.GetGroup(TownMatcher.TownEquipmentMenu);
        }

        protected override ICollector<InputEntity> GetTrigger(IContext<InputEntity> context) =>
            context.CreateCollector(
                InputMatcher.TownBestiaryMenuToggleRequested.Added(),
                InputMatcher.TownBestiaryMenuCloseRequested.Added());

        protected override bool Filter(InputEntity entity) =>
            entity.isTownBestiaryMenuToggleRequested || entity.isTownBestiaryMenuCloseRequested;

        protected override void Execute(List<InputEntity> entities)
        {
            var menu = _menus.GetSingleEntity();

            for (var i = 0; i < entities.Count; i++)
            {
                var request = entities[i];

                if (menu != null)
                {
                    if (request.isTownBestiaryMenuCloseRequested)
                        menu.isTownBestiaryMenuOpened = false;
                    else if (request.isTownBestiaryMenuToggleRequested)
                        menu.isTownBestiaryMenuOpened = !menu.isTownBestiaryMenuOpened;

                    if (menu.isTownBestiaryMenuOpened)
                        CloseOthers();
                }

                request.isTownBestiaryMenuToggleRequested = false;
                request.isTownBestiaryMenuCloseRequested = false;
                request.isDestructed = true;
            }
        }

        private void CloseOthers()
        {
            var buildMenu = _buildMenus.GetSingleEntity();

            if (buildMenu != null)
                buildMenu.isTownBuildMenuOpened = false;

            var researchMenu = _researchMenus.GetSingleEntity();

            if (researchMenu != null)
                researchMenu.isTownResearchMenuOpened = false;

            var equipmentMenu = _equipmentMenus.GetSingleEntity();

            if (equipmentMenu != null)
                equipmentMenu.isTownEquipmentMenuOpened = false;
        }
    }
}
