using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    public class TownBuildMenuRenderSystem : ReactiveSystem<TownEntity>
    {
        private readonly IGroup<TownEntity> _menus;
        private readonly IGroup<TownEntity> _buildings;
        private readonly IGroup<TownEntity> _exchequer;

        private readonly List<TownEntity> _buildingsBuffer = new(16);

        public TownBuildMenuRenderSystem() : base(Contexts.sharedInstance.town)
        {
            var townContext = Contexts.sharedInstance.town;

            _menus = townContext.GetGroup(TownMatcher.TownBuildMenu);
            _buildings = townContext.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBuilding,
                    TownMatcher.TownBuildingType,
                    TownMatcher.TownBuildingLevel,
                    TownMatcher.TownBuildingConfig));
            _exchequer = townContext.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownResources,
                    TownMatcher.TownGold,
                    TownMatcher.TownStone,
                    TownMatcher.TownCrystal,
                    TownMatcher.TownWood,
                    TownMatcher.TownKnowledge));
        }

        protected override ICollector<TownEntity> GetTrigger(IContext<TownEntity> context) =>
            context.CreateCollector(
                TownMatcher.TownBuildMenuOpened.Added(),
                TownMatcher.TownBuildingLevel.Added(),
                // Affordability follows the stock while the menu is open.
                TownMatcher.TownGold.Added(),
                TownMatcher.TownStone.Added(),
                TownMatcher.TownCrystal.Added(),
                TownMatcher.TownWood.Added(),
                TownMatcher.TownKnowledge.Added());

        protected override bool Filter(TownEntity entity) => entity.isEnabled;

        protected override void Execute(List<TownEntity> entities)
        {
            var menu = _menus.GetSingleEntity();

            if (menu == null || !menu.isTownBuildMenuOpened)
                return;

            var exchequer = _exchequer.GetSingleEntity();
            var buildings = _buildings.GetEntities(_buildingsBuffer);

            for (var i = 0; i < buildings.Count; i++)
            {
                var building = buildings[i];
                var levels = building.townBuildingConfig.Value.Levels;
                var level = building.townBuildingLevel.Value;

                for (var levelIndex = 0; levelIndex < levels.Length; levelIndex++)
                {
                    var data = levels[levelIndex];
                    string missing = null;

                    // What is built stays built, even without the building it needs now.
                    var isReady = level > levelIndex
                        || TownBuildingRequirement.IsMet(data, buildings, out missing);

                    menu.townBuildMenu.Value.SetSlot(
                        building.townBuildingType.Value,
                        levelIndex,
                        data,
                        isReady ? GetSlotState(level, levelIndex, exchequer, data.Cost) : TownBuildSlotState.Locked,
                        missing);
                }
            }
        }

        private static TownBuildSlotState GetSlotState(int level, int levelIndex, TownEntity exchequer, in TownCost cost)
        {
            if (level > levelIndex)
                return TownBuildSlotState.Built;

            if (level < levelIndex)
                return TownBuildSlotState.Locked;

            return exchequer != null && exchequer.CanAfford(cost)
                ? TownBuildSlotState.Available
                : TownBuildSlotState.Unaffordable;
        }
    }
}
