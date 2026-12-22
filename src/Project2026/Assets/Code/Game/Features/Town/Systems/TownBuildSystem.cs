using Code.Infrastructure.Persistence;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    public class TownBuildSystem : ReactiveSystem<InputEntity>
    {
        private readonly IUserProgressService _progress;
        private readonly IGroup<TownEntity> _menus;
        private readonly IGroup<TownEntity> _buildings;
        private readonly IGroup<TownEntity> _exchequer;

        private readonly List<TownEntity> _buildingsBuffer = new(16);

        public TownBuildSystem(IUserProgressService progress) : base(Contexts.sharedInstance.input)
        {
            _progress = progress;
            var townContext = Contexts.sharedInstance.town;

            _menus = townContext.GetGroup(TownMatcher.TownBuildMenu);
            _buildings = townContext.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBuilding,
                    TownMatcher.TownBuildingType,
                    TownMatcher.TownBuildingLevel,
                    TownMatcher.TownBuildingMaxLevel,
                    TownMatcher.TownBuildingConfig));
            _exchequer = townContext.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownExchequer,
                    TownMatcher.TownResources,
                    TownMatcher.TownGold,
                    TownMatcher.TownStone,
                    TownMatcher.TownCrystal,
                    TownMatcher.TownWood,
                    TownMatcher.TownKnowledge));
        }

        protected override ICollector<InputEntity> GetTrigger(IContext<InputEntity> context) =>
            context.CreateCollector(InputMatcher.TownBuildRequested.Added());

        protected override bool Filter(InputEntity entity) => entity.hasTownBuildRequested;

        protected override void Execute(List<InputEntity> entities)
        {
            var menu = _menus.GetSingleEntity();
            var isMenuOpened = menu != null && menu.isTownBuildMenuOpened;

            for (var i = 0; i < entities.Count; i++)
            {
                var request = entities[i];

                // The menu stays open when the building could not be paid for.
                if (isMenuOpened && Build(request.townBuildRequested.Value))
                {
                    menu.isTownBuildMenuOpened = false;
                    isMenuOpened = false;
                }

                request.RemoveTownBuildRequested();
                request.isDestructed = true;
            }
        }

        private bool Build(BuildingType type)
        {
            var exchequer = _exchequer.GetSingleEntity();

            if (exchequer == null)
                return false;

            var buildings = _buildings.GetEntities(_buildingsBuffer);

            for (var i = 0; i < buildings.Count; i++)
            {
                var building = buildings[i];

                if (building.townBuildingType.Value != type)
                    continue;

                var level = building.townBuildingLevel.Value;

                if (level >= building.townBuildingMaxLevel.Value)
                    continue;

                var levels = building.townBuildingConfig.Value.Levels;

                if (level < levels.Length && !TownBuildingRequirement.IsMet(levels[level], buildings, out _))
                    return false;

                var cost = level < levels.Length ? levels[level].Cost : default;

                if (!exchequer.CanAfford(cost))
                    return false;

                exchequer.Spend(cost);

                var nextLevel = level + 1;
                building.ReplaceTownBuildingLevel(nextLevel);
                building.isTownBuildingBuilt = true;

                _progress.SetBuildingLevel(type, nextLevel);
                _progress.SetTownResources(
                    exchequer.townGold.Value,
                    exchequer.townStone.Value,
                    exchequer.townCrystal.Value,
                    exchequer.townWood.Value,
                    exchequer.townKnowledge.Value);

                return true;
            }

            return false;
        }
    }
}
