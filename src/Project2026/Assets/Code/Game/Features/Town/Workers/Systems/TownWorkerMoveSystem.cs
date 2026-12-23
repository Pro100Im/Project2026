using Code.Game.Common.Random;
using Code.Game.Common.Time;
using Code.Game.Features.Town.Citizens;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town.Workers.Systems
{
    /// <summary>
    /// Leads workers through their round: work at the building or inside it, carry to the castle, return. A run always takes
    /// the same time, whatever the distance is: the speed is what is left of the path over what is left of the time.
    /// </summary>
    public class TownWorkerMoveSystem : IExecuteSystem
    {
        // Almost vertical steps keep the side the worker already looks at.
        private const float TurnThreshold = 0.05f;

        // This near to the line between the work place and the approach the worker is on it and keeps to it.
        private const float ApproachDistance = 0.3f;

        private readonly ITimeService _time;
        private readonly IRandomService _random;

        private readonly IGroup<TownEntity> _maps;
        private readonly IGroup<TownEntity> _buildings;
        private readonly IGroup<TownEntity> _workers;

        private readonly List<TownEntity> _buildingsBuffer = new(16);
        private readonly List<TownEntity> _workersBuffer = new(16);

        public TownWorkerMoveSystem(ITimeService time, IRandomService random)
        {
            _time = time;
            _random = random;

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
                    TownMatcher.TownView));
            _workers = town.GetGroup(TownMatcher.TownWorker);
        }

        public void Execute()
        {
            var entity = _maps.GetSingleEntity();

            if (entity == null)
                return;

            var map = entity.townWalkMap.Value;
            var area = entity.townWalkArea.Value;
            var deltaTime = _time.TownDeltaTime;

            _buildings.GetEntities(_buildingsBuffer);
            var workers = _workers.GetEntities(_workersBuffer);

            for (var i = 0; i < workers.Count; i++)
            {
                var worker = workers[i];
                var building = GetBuilding(worker.townWorkerHome.Building);

                if (building == null)
                    continue;

                if (worker.townWorkerMapVersion.Value != map.Version)
                    AdaptToMap(map, area, building, worker);

                if (worker.townWorkerState.Value != TownWorkerState.Work)
                    Move(worker, deltaTime);

                worker.ReplaceTownWorkerTimer(worker.townWorkerTimer.Value - deltaTime);

                if (worker.townWorkerTimer.Value <= 0f)
                    Advance(map, area, building, worker);
            }
        }

        private TownEntity GetBuilding(BuildingType type)
        {
            for (var i = 0; i < _buildingsBuffer.Count; i++)
            {
                if (_buildingsBuffer[i].townBuildingType.Value == type)
                    return _buildingsBuffer[i];
            }

            return null;
        }

        // The town was rebuilt: keep the state and the time, only the way changes.
        private static void AdaptToMap(TownWalkMap map, TownWalkArea area, TownEntity building, TownEntity worker)
        {
            worker.ReplaceTownWorkerMapVersion(map.Version);

            if (worker.townWorkerState.Value == TownWorkerState.Work)
            {
                StandAtWork(building, worker);
                return;
            }

            if (TryFindWay(map, area, building, worker, worker.townWorkerState.Value))
                return;

            // No way: straight to where the old one ended.
            var path = worker.townCitizenPath;

            path.Points[0] = worker.townWorkerState.Value == TownWorkerState.Carry &&
                TownWorkerPlaces.TryGetDrop(
                    map, area, building.townBuildingConfig.Value.Worker, worker.townWorkerHome.Slot, out var drop)
                    ? drop
                    : TownWorkerPlaces.GetWork(building, worker, out _);
            path.Length = 1;
            path.Index = 0;
        }

        private static void Move(TownEntity worker, float deltaTime)
        {
            var path = worker.townCitizenPath;
            var position = worker.townCitizenPosition.Value;
            var left = worker.townWorkerTimer.Value;
            var length = GetLength(path, position);
            var step = left > deltaTime ? length * deltaTime / left : float.MaxValue;

            while (step > 0f && path.Index < path.Length)
            {
                var offset = path.Points[path.Index] - position;
                var distance = offset.magnitude;

                if (Mathf.Abs(offset.x) > TurnThreshold)
                    worker.isTownCitizenFacingLeft = offset.x < 0f;

                if (distance > step)
                {
                    position += offset * (step / distance);
                    break;
                }

                position = path.Points[path.Index];
                step -= distance;
                path.Index++;
            }

            worker.ReplaceTownCitizenPosition(position);
        }

        private static float GetLength(TownCitizenPath path, Vector2 position)
        {
            var length = 0f;

            for (var i = path.Index; i < path.Length; i++)
            {
                length += Vector2.Distance(position, path.Points[i]);
                position = path.Points[i];
            }

            return length;
        }

        private void Advance(TownWalkMap map, TownWalkArea area, TownEntity building, TownEntity worker)
        {
            var config = building.townBuildingConfig.Value.Worker;

            switch (worker.townWorkerState.Value)
            {
                case TownWorkerState.Work:
                    // With no way to the castle the worker goes on working and tries again later.
                    if (TryRun(map, area, building, worker, TownWorkerState.Carry))
                        AddTime(worker, config.RunDuration);
                    else
                        AddTime(worker, config.WorkDuration);
                    break;

                case TownWorkerState.Carry:
                    Deliver(building, worker);
                    worker.isTownWorkerInside =
                        config.IsAlwaysInside || _random.GetGlobalRandom(0f, 1f) < config.InsideChance;

                    if (TryRun(map, area, building, worker, TownWorkerState.Return))
                        AddTime(worker, config.RunDuration);
                    else
                        StartWork(building, worker, config);
                    break;

                case TownWorkerState.Return:
                    StartWork(building, worker, config);
                    break;
            }
        }

        private static void StartWork(TownEntity building, TownEntity worker, TownWorkerConfig config)
        {
            StandAtWork(building, worker);
            worker.ReplaceTownWorkerState(TownWorkerState.Work);
            AddTime(worker, config.WorkDuration);
        }

        private static void StandAtWork(TownEntity building, TownEntity worker)
        {
            worker.ReplaceTownCitizenPosition(TownWorkerPlaces.GetWork(building, worker, out var faceLeft));
            worker.isTownCitizenFacingLeft = faceLeft;
        }

        private static void Deliver(TownEntity building, TownEntity worker)
        {
            if (!building.townBuildingConfig.Value.TryGetProduction(
                    building.townBuildingLevel.Value, out _, out var amount))
                return;

            building.ReplaceTownResourceGainPosition(worker.townCitizenPosition.Value);
            building.AddProduction(amount);
        }

        private static bool TryRun(
            TownWalkMap map, TownWalkArea area, TownEntity building, TownEntity worker, TownWorkerState state)
        {
            if (!TryFindWay(map, area, building, worker, state))
                return false;

            worker.ReplaceTownWorkerState(state);
            return true;
        }

        // The walk map ends in front of the building; the last step to the work place, and the first one from it,
        // goes straight between the place and the approach.
        private static bool TryFindWay(
            TownWalkMap map, TownWalkArea area, TownEntity building, TownEntity worker, TownWorkerState state)
        {
            var path = worker.townCitizenPath;
            var position = worker.townCitizenPosition.Value;
            var work = TownWorkerPlaces.GetWork(building, worker, out _);

            if (!TownWorkerPlaces.TryGetApproach(map, building, worker, work, out var approach))
                return false;

            var isAtBuilding = GetDistance(position, work, approach) < ApproachDistance;

            if (state == TownWorkerState.Return)
            {
                if (isAtBuilding)
                {
                    path.Length = 0;
                    path.Index = 0;
                }
                else if (!map.TryFindPath(position, approach, path))
                {
                    return false;
                }

                if (path.Length >= path.Points.Length)
                    return false;

                path.Points[path.Length++] = work;
                return true;
            }

            if (!TownWorkerPlaces.TryGetDrop(
                    map, area, building.townBuildingConfig.Value.Worker, worker.townWorkerHome.Slot, out var drop) ||
                !map.TryFindPath(isAtBuilding ? approach : position, drop, path))
                return false;

            if (!isAtBuilding)
                return true;

            if (path.Length >= path.Points.Length)
                return false;

            System.Array.Copy(path.Points, 0, path.Points, 1, path.Length);
            path.Points[0] = approach;
            path.Length++;
            return true;
        }

        private static float GetDistance(Vector2 point, Vector2 from, Vector2 to)
        {
            var line = to - from;
            var t = line.sqrMagnitude > 0f ? Mathf.Clamp01(Vector2.Dot(point - from, line) / line.sqrMagnitude) : 0f;

            return Vector2.Distance(point, from + (line * t));
        }

        // The timer is a bit below zero here; keeping that makes every round exactly as long as configured.
        private static void AddTime(TownEntity worker, float duration) =>
            worker.ReplaceTownWorkerTimer(worker.townWorkerTimer.Value + duration);
    }
}
