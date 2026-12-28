using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Research.Systems
{
    public class TownResearchMenuToggleSystem : ReactiveSystem<InputEntity>
    {
        private readonly IGroup<TownEntity> _menus;
        private readonly IGroup<TownEntity> _buildMenus;
        private readonly IGroup<TownEntity> _equipmentMenus;
        private readonly IGroup<TownEntity> _bestiaryMenus;

        public TownResearchMenuToggleSystem() : base(Contexts.sharedInstance.input)
        {
            var town = Contexts.sharedInstance.town;
            _menus = town.GetGroup(TownMatcher.TownResearchMenu);
            _buildMenus = town.GetGroup(TownMatcher.TownBuildMenu);
            _equipmentMenus = town.GetGroup(TownMatcher.TownEquipmentMenu);
            _bestiaryMenus = town.GetGroup(TownMatcher.TownBestiaryMenu);
        }

        protected override ICollector<InputEntity> GetTrigger(IContext<InputEntity> context) =>
            context.CreateCollector(
                InputMatcher.TownResearchMenuToggleRequested.Added(),
                InputMatcher.TownResearchMenuCloseRequested.Added());

        protected override bool Filter(InputEntity entity) =>
            entity.isTownResearchMenuToggleRequested || entity.isTownResearchMenuCloseRequested;

        protected override void Execute(List<InputEntity> entities)
        {
            var menu = _menus.GetSingleEntity();

            for (var i = 0; i < entities.Count; i++)
            {
                var request = entities[i];

                if (menu != null)
                {
                    if (request.isTownResearchMenuCloseRequested)
                        menu.isTownResearchMenuOpened = false;
                    else if (request.isTownResearchMenuToggleRequested)
                        menu.isTownResearchMenuOpened = !menu.isTownResearchMenuOpened;

                    if (menu.isTownResearchMenuOpened)
                    {
                        CloseBuildMenu();
                        CloseEquipmentMenu();
                        CloseBestiaryMenu();
                    }
                }

                request.isTownResearchMenuToggleRequested = false;
                request.isTownResearchMenuCloseRequested = false;
                request.isDestructed = true;
            }
        }

        private void CloseBuildMenu()
        {
            var buildMenu = _buildMenus.GetSingleEntity();

            if (buildMenu != null)
                buildMenu.isTownBuildMenuOpened = false;
        }

        private void CloseEquipmentMenu()
        {
            var equipmentMenu = _equipmentMenus.GetSingleEntity();

            if (equipmentMenu != null)
                equipmentMenu.isTownEquipmentMenuOpened = false;
        }

        private void CloseBestiaryMenu()
        {
            var bestiaryMenu = _bestiaryMenus.GetSingleEntity();

            if (bestiaryMenu != null)
                bestiaryMenu.isTownBestiaryMenuOpened = false;
        }
    }
}
