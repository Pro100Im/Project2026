using Code.Game.Common.Time;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town.Workers.Systems
{
    /// <summary>Makes a building twitch with every strike of a worker inside it.</summary>
    public class TownBuildingShakeSystem : IExecuteSystem
    {
        private const float Swings = 2f;

        private readonly ITimeService _time;

        private readonly IGroup<TownEntity> _buildings;
        private readonly IGroup<TownEntity> _workers;

        private readonly List<TownEntity> _buildingsBuffer = new(16);
        private readonly List<TownEntity> _workersBuffer = new(16);

        public TownBuildingShakeSystem(ITimeService time)
        {
            _time = time;

            var town = Contexts.sharedInstance.town;
            _buildings = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBuildingType,
                    TownMatcher.TownBuildingConfig,
                    TownMatcher.TownView));
            _workers = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownWorker,
                    TownMatcher.TownWorkerInside));
        }

        public void Execute()
        {
            var deltaTime = _time.TownDeltaTime;
            var buildings = _buildings.GetEntities(_buildingsBuffer);
            var workers = _workers.GetEntities(_workersBuffer);

            for (var i = 0; i < buildings.Count; i++)
            {
                var building = buildings[i];
                var config = building.townBuildingConfig.Value.Worker;

                if (!config)
                    continue;

                if (IsStruck(building.townBuildingType.Value, config, workers, deltaTime))
                {
                    var origin = building.hasTownBuildingShake
                        ? building.townBuildingShake.Origin
                        : building.townView.Value.transform.position;

                    building.ReplaceTownBuildingShake(origin, config.ShakeDuration);
                }

                if (building.hasTownBuildingShake)
                    Shake(building, config, deltaTime);
            }
        }

        private static bool IsStruck(
            BuildingType type, TownWorkerConfig config, List<TownEntity> workers, float deltaTime)
        {
            for (var i = 0; i < workers.Count; i++)
            {
                var worker = workers[i];

                if (worker.townWorkerHome.Building != type || worker.townWorkerState.Value != TownWorkerState.Work)
                    continue;

                var time = config.WorkDuration - worker.townWorkerTimer.Value;

                if (GetStrikes(config, time) > GetStrikes(config, time - deltaTime))
                    return true;
            }

            return false;
        }

        private static int GetStrikes(TownWorkerConfig config, float time) =>
            Mathf.FloorToInt(((time * config.Work.Fps) - config.StrikeFrame) / Mathf.Max(1, config.Work.Frames.Length));

        private static void Shake(TownEntity building, TownWorkerConfig config, float deltaTime)
        {
            var shake = building.townBuildingShake;
            var transform = building.townView.Value.transform;
            var left = shake.Left - deltaTime;

            if (left <= 0f)
            {
                transform.position = shake.Origin;
                building.RemoveTownBuildingShake();
                return;
            }

            var fade = left / config.ShakeDuration;
            var offset = Mathf.Sin((1f - fade) * Swings * 2f * Mathf.PI) * fade * config.ShakeStrength;

            transform.position = shake.Origin + new Vector3(offset, 0f, 0f);
            building.ReplaceTownBuildingShake(shake.Origin, left);
        }
    }
}
