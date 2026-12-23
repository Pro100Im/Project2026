using Code.Game.Common.Entity;
using Code.Game.Features.Town.Citizens;
using Code.Game.StaticData.Configs;
using Code.Infrastructure.View;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town.Workers.Systems
{
    /// <summary>Keeps as many workers at a building as its level gives.</summary>
    public class TownWorkerSpawnSystem : IExecuteSystem
    {
        private readonly IGroup<TownEntity> _maps;
        private readonly IGroup<TownEntity> _buildings;
        private readonly IGroup<TownEntity> _workers;

        private readonly List<TownEntity> _buildingsBuffer = new(16);
        private readonly List<TownEntity> _workersBuffer = new(16);

        public TownWorkerSpawnSystem()
        {
            var town = Contexts.sharedInstance.town;
            _maps = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownWalkArea,
                    TownMatcher.TownWalkMap));
            _buildings = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBuildingType,
                    TownMatcher.TownBuildingLevel,
                    TownMatcher.TownBuildingConfig,
                    TownMatcher.TownBuildingWorkers,
                    TownMatcher.TownView));
            _workers = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownWorker,
                    TownMatcher.TownWorkerHome));
        }

        public void Execute()
        {
            var entity = _maps.GetSingleEntity();

            if (entity == null || entity.townWalkMap.Value.OpenCount == 0)
                return;

            var buildings = _buildings.GetEntities(_buildingsBuffer);

            for (var i = 0; i < buildings.Count; i++)
            {
                var building = buildings[i];
                var config = building.townBuildingConfig.Value;

                if (!config.Worker)
                    continue;

                var target = config.GetWorkerCount(building.townBuildingLevel.Value);

                if (building.townBuildingWorkers.Value != target)
                    building.ReplaceTownBuildingWorkers(target);

                var count = DespawnExtra(building.townBuildingType.Value, target);

                // Beside the walk area, not under it: an entity view also handles the registrars of its children.
                var parent = entity.townWalkArea.Value.transform.parent;

                for (; count < target; count++)
                    Spawn(entity.townWalkMap.Value, parent, building, count, target);
            }
        }

        // Slots are filled in order, so the number of workers is also the next free slot.
        private int DespawnExtra(BuildingType type, int target)
        {
            var workers = _workers.GetEntities(_workersBuffer);
            var count = 0;

            for (var i = 0; i < workers.Count; i++)
            {
                var worker = workers[i];

                if (worker.townWorkerHome.Building != type)
                    continue;

                if (worker.townWorkerHome.Slot < target)
                {
                    count++;
                    continue;
                }

                var view = worker.townCitizenView.Value.GetComponent<TownEntityBehaviour>();
                view.ReleaseEntity();
                Object.Destroy(view.gameObject);
                worker.Destroy();
            }

            return count;
        }

        private static void Spawn(TownWalkMap map, Transform parent, TownEntity building, int slot, int count)
        {
            var config = building.townBuildingConfig.Value.Worker;

            // Spread over the whole trip, so the workers do not run in a row.
            var delay = (config.WorkDuration + (config.RunDuration * 2f)) * slot / count;

            var worker = CreateTownEntity.Empty();
            worker.isTownWorker = true;
            worker.isTownWorkerInside = config.IsAlwaysInside;
            worker.AddTownWorkerHome(building.townBuildingType.Value, slot);

            var position = TownWorkerPlaces.GetWork(building, worker, out var faceLeft);
            worker.isTownCitizenFacingLeft = faceLeft;
            worker.AddTownWorkerState(TownWorkerState.Work);
            worker.AddTownWorkerTimer(config.WorkDuration + delay);
            worker.AddTownWorkerMapVersion(map.Version);
            worker.AddTownCitizenPosition(position);
            worker.AddTownCitizenPath(new Vector2[TownWalkMap.MaxPathPoints], 0, 0);

            var view = Object.Instantiate(config.Prefab, position, Quaternion.identity, parent);
            view.SetEntity(worker);
        }
    }
}
