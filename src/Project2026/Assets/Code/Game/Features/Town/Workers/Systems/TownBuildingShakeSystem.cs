using Code.Game.Common.Time;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town.Workers.Systems
{
    /// <summary>
    /// Makes a building twitch with every strike of a worker inside it, and a target outside with every strike at it.
    /// </summary>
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
            _workers = town.GetGroup(TownMatcher.TownWorker);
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

                for (var w = 0; w < workers.Count; w++)
                {
                    if (workers[w].townWorkerHome.Building == building.townBuildingType.Value &&
                        IsStriking(config, workers[w], deltaTime))
                        Strike(building, config, workers[w]);
                }

                if (building.hasTownBuildingShake)
                    ShakeBuilding(building, config, deltaTime);

                if (building.hasTownWorkerTargets)
                    ShakeTargets(building.townWorkerTargets.Value, config, deltaTime);
            }
        }

        private static bool IsStriking(TownWorkerConfig config, TownEntity worker, float deltaTime)
        {
            if (worker.townWorkerState.Value != TownWorkerState.Work)
                return false;

            var time = config.WorkDuration - worker.townWorkerTimer.Value;

            return GetStrikes(config, time) > GetStrikes(config, time - deltaTime);
        }

        private static int GetStrikes(TownWorkerConfig config, float time) =>
            Mathf.FloorToInt(((time * config.Work.Fps) - config.StrikeFrame) / Mathf.Max(1, config.Work.Frames.Length));

        private static void Strike(TownEntity building, TownWorkerConfig config, TownEntity worker)
        {
            if (worker.isTownWorkerInside)
            {
                var origin = building.hasTownBuildingShake
                    ? building.townBuildingShake.Origin
                    : building.townView.Value.transform.position;

                building.ReplaceTownBuildingShake(origin, config.ShakeDuration);
                return;
            }

            if (TownWorkerPlaces.TryGetTarget(building, worker.townWorkerHome.Slot, out var index))
                building.townWorkerTargets.Value[index].ShakeLeft = config.ShakeDuration;
        }

        private static void ShakeBuilding(TownEntity building, TownWorkerConfig config, float deltaTime)
        {
            var shake = building.townBuildingShake;
            var left = shake.Left - deltaTime;

            building.townView.Value.transform.position = GetShaken(shake.Origin, config, left);

            if (left > 0f)
                building.ReplaceTownBuildingShake(shake.Origin, left);
            else
                building.RemoveTownBuildingShake();
        }

        private static void ShakeTargets(TownWorkerTarget[] targets, TownWorkerConfig config, float deltaTime)
        {
            for (var i = 0; i < targets.Length; i++)
            {
                if (targets[i].ShakeLeft <= 0f || !targets[i].View)
                    continue;

                targets[i].ShakeLeft -= deltaTime;
                targets[i].View.position = GetShaken(targets[i].Origin, config, targets[i].ShakeLeft);
            }
        }

        private static Vector3 GetShaken(Vector3 origin, TownWorkerConfig config, float left)
        {
            if (left <= 0f)
                return origin;

            var fade = left / config.ShakeDuration;
            var offset = Mathf.Sin((1f - fade) * Swings * 2f * Mathf.PI) * fade * config.ShakeStrength;

            return origin + new Vector3(offset, 0f, 0f);
        }
    }
}
