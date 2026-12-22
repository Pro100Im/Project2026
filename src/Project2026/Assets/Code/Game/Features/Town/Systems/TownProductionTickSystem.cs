using Code.Game.Common.Time;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Town.Systems
{
    public class TownProductionTickSystem : IExecuteSystem
    {
        private readonly ITimeService _timeService;

        private readonly IGroup<TownEntity> _buildings;
        private readonly List<TownEntity> _buildingsBuffer = new(8);

        public TownProductionTickSystem(ITimeService timeService)
        {
            _timeService = timeService;

            _buildings = Contexts.sharedInstance.town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBuilding,
                    TownMatcher.TownBuildingConfig,
                    TownMatcher.TownBuildingLevel,
                    TownMatcher.TownBuildingWorkers,
                    TownMatcher.TownProductionCooldown));
        }

        public void Execute()
        {
            var buildings = _buildings.GetEntities(_buildingsBuffer);

            for (var i = 0; i < buildings.Count; i++)
            {
                var building = buildings[i];

                if (building.townBuildingLevel.Value <= 0)
                    continue;

                if (building.townBuildingConfig.Value.Resource == TownResource.None)
                    continue;

                // Brought by the workers instead, see TownWorkerMoveSystem.
                if (building.townBuildingConfig.Value.Worker)
                    continue;

                if (!building.townBuildingConfig.Value.TryGetProduction(
                        building.townBuildingLevel.Value,
                        out var interval,
                        out var amount))
                    continue;

                var cooldown = building.townProductionCooldown.Value - _timeService.TownDeltaTime;

                if (cooldown > 0f)
                {
                    building.ReplaceTownProductionCooldown(cooldown);
                    continue;
                }

                building.ReplaceTownProductionCooldown(interval);

                building.AddProduction(building.townBuildingWorkers.Value * amount);
            }
        }
    }
}
