using Code.Game.Common.Random;
using Code.Game.Common.Time;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town.Citizens.Systems
{
    /// <summary>
    /// When a citizen has stood or hammered long enough, sends them for a walk or to repair a building.
    /// </summary>
    public class TownCitizenDecisionSystem : IExecuteSystem
    {
        private readonly TownCitizensConfig _config;
        private readonly ITimeService _time;
        private readonly IRandomService _random;

        private readonly IGroup<TownEntity> _maps;
        private readonly IGroup<TownEntity> _citizens;
        private readonly List<TownEntity> _citizensBuffer = new(16);

        public TownCitizenDecisionSystem(TownCitizensConfig config, ITimeService time, IRandomService random)
        {
            _config = config;
            _time = time;
            _random = random;

            var town = Contexts.sharedInstance.town;
            _maps = town.GetGroup(TownMatcher.TownWalkMap);
            _citizens = town.GetGroup(TownMatcher.TownCitizen);
        }

        public void Execute()
        {
            var entity = _maps.GetSingleEntity();

            if (entity == null || entity.townWalkMap.Value.OpenCount == 0)
                return;

            var map = entity.townWalkMap.Value;
            var citizens = _citizens.GetEntities(_citizensBuffer);

            for (var i = 0; i < citizens.Count; i++)
            {
                var citizen = citizens[i];
                var state = citizen.townCitizenState.Value;

                if (state == TownCitizenState.Walk)
                    continue;

                var timer = citizen.townCitizenTimer.Value - _time.TownDeltaTime;
                citizen.ReplaceTownCitizenTimer(timer);

                if (timer > 0f)
                    continue;

                if (state == TownCitizenState.Repair)
                {
                    map.Spots[citizen.townCitizenRepairSpot.Value].Occupied = false;
                    citizen.RemoveTownCitizenRepairSpot();
                    citizen.ReplaceTownCitizenState(TownCitizenState.Idle);
                    citizen.ReplaceTownCitizenTimer(
                        _random.GetGlobalRandom(_config.IdleDuration.x, _config.IdleDuration.y));
                    continue;
                }

                if (_random.GetGlobalRandom(0f, 1f) >= _config.RepairChance || !TryGoRepair(map, citizen))
                    GoWalk(map, citizen);
            }
        }

        private bool TryGoRepair(TownWalkMap map, TownEntity citizen)
        {
            // Reservoir pick: every free spot is equally likely.
            var picked = -1;
            var seen = 0;

            for (var i = 0; i < map.SpotCount; i++)
            {
                if (map.Spots[i].Valid && !map.Spots[i].Occupied && _random.GetGlobalRandom(0, ++seen) == 0)
                    picked = i;
            }

            if (picked < 0 || !TrySend(map, citizen, map.Spots[picked].Position))
                return false;

            map.Spots[picked].Occupied = true;
            citizen.AddTownCitizenRepairSpot(picked);
            return true;
        }

        private void GoWalk(TownWalkMap map, TownEntity citizen) =>
            TrySend(map, citizen, map.GetOpenPosition(_random.GetGlobalRandom(0, map.OpenCount)));

        private static bool TrySend(TownWalkMap map, TownEntity citizen, Vector2 target)
        {
            if (!map.TryFindPath(citizen.townCitizenPosition.Value, target, citizen.townCitizenPath))
                return false;

            citizen.ReplaceTownCitizenState(TownCitizenState.Walk);
            return true;
        }
    }
}
