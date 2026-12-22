using Code.Game.Common.Random;
using Code.Game.Common.Time;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town.Citizens.Systems
{
    /// <summary>Moves citizens along their paths; at the end they start to repair or just stand.</summary>
    public class TownCitizenMoveSystem : IExecuteSystem
    {
        // Almost vertical steps keep the side the citizen already looks at.
        private const float TurnThreshold = 0.05f;

        private readonly TownCitizensConfig _config;
        private readonly ITimeService _time;
        private readonly IRandomService _random;

        private readonly IGroup<TownEntity> _maps;
        private readonly IGroup<TownEntity> _citizens;
        private readonly List<TownEntity> _citizensBuffer = new(16);

        public TownCitizenMoveSystem(TownCitizensConfig config, ITimeService time, IRandomService random)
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

            if (entity == null)
                return;

            var citizens = _citizens.GetEntities(_citizensBuffer);
            var step = _config.Speed * _time.TownDeltaTime;

            for (var i = 0; i < citizens.Count; i++)
            {
                if (citizens[i].townCitizenState.Value != TownCitizenState.Walk)
                    continue;

                Move(citizens[i], step);

                if (citizens[i].townCitizenPath.Index >= citizens[i].townCitizenPath.Length)
                    Arrive(entity.townWalkMap.Value, citizens[i]);
            }
        }

        private static void Move(TownEntity citizen, float step)
        {
            var path = citizen.townCitizenPath;
            var position = citizen.townCitizenPosition.Value;

            while (step > 0f && path.Index < path.Length)
            {
                var target = path.Points[path.Index];
                var offset = target - position;
                var distance = offset.magnitude;

                if (Mathf.Abs(offset.x) > TurnThreshold)
                    citizen.isTownCitizenFacingLeft = offset.x < 0f;

                if (distance > step)
                {
                    position += offset * (step / distance);
                    break;
                }

                position = target;
                step -= distance;
                path.Index++;
            }

            citizen.ReplaceTownCitizenPosition(position);
        }

        private void Arrive(TownWalkMap map, TownEntity citizen)
        {
            var isRepair = citizen.hasTownCitizenRepairSpot;
            var duration = isRepair ? _config.RepairDuration : _config.IdleDuration;

            if (isRepair)
                citizen.isTownCitizenFacingLeft = map.Spots[citizen.townCitizenRepairSpot.Value].FaceLeft;

            citizen.ReplaceTownCitizenState(isRepair ? TownCitizenState.Repair : TownCitizenState.Idle);
            citizen.ReplaceTownCitizenTimer(_random.GetGlobalRandom(duration.x, duration.y));
        }
    }
}
