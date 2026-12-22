using Code.Game.Common.Entity;
using Code.Game.Common.Random;
using Code.Game.StaticData.Configs;
using Code.Infrastructure.View;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town.Citizens.Systems
{
    /// <summary>
    /// Keeps as many citizens as the level of Houses gives. Those of an opened town are already spread over it,
    /// those added later come out of the houses.
    /// </summary>
    public class TownCitizenSpawnSystem : IExecuteSystem
    {
        private readonly TownCitizensConfig _config;
        private readonly IRandomService _random;

        private readonly IGroup<TownEntity> _maps;
        private readonly IGroup<TownEntity> _buildings;
        private readonly IGroup<TownEntity> _citizens;

        private readonly List<TownEntity> _buildingsBuffer = new(16);
        private readonly List<TownEntity> _citizensBuffer = new(16);

        private bool _isTownOpened;

        public TownCitizenSpawnSystem(TownCitizensConfig config, IRandomService random)
        {
            _config = config;
            _random = random;

            var town = Contexts.sharedInstance.town;
            _maps = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownWalkArea,
                    TownMatcher.TownWalkMap));
            _buildings = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBuildingType,
                    TownMatcher.TownBuildingLevel));
            _citizens = town.GetGroup(TownMatcher.TownCitizen);
        }

        public void Execute()
        {
            var entity = _maps.GetSingleEntity();

            if (entity == null || entity.townWalkMap.Value.OpenCount == 0)
                return;

            var map = entity.townWalkMap.Value;
            var target = _config.GetCount(GetHousesLevel());

            // Beside the walk area, not under it: an entity view also handles the registrars of its children.
            var parent = entity.townWalkArea.Value.transform.parent;

            for (var count = _citizens.count; count < target; count++)
                Spawn(map, parent);

            if (_citizens.count > target)
                Despawn(map, _citizens.count - target);

            _isTownOpened = true;
        }

        private int GetHousesLevel()
        {
            var buildings = _buildings.GetEntities(_buildingsBuffer);

            for (var i = 0; i < buildings.Count; i++)
            {
                if (buildings[i].townBuildingType.Value == BuildingType.Houses)
                    return buildings[i].townBuildingLevel.Value;
            }

            return 0;
        }

        private void Spawn(TownWalkMap map, Transform parent)
        {
            var position = _isTownOpened && TryGetHousePosition(map, out var house)
                ? house
                : map.GetOpenPosition(_random.GetGlobalRandom(0, map.OpenCount));

            var citizen = CreateTownEntity.Empty();
            citizen.isTownCitizen = true;
            citizen.isTownCitizenFacingLeft = _random.GetGlobalRandom(0, 2) == 0;
            citizen.AddTownCitizenPosition(position);
            citizen.AddTownCitizenPath(new Vector2[TownWalkMap.MaxPathPoints], 0, 0);
            citizen.AddTownCitizenState(TownCitizenState.Idle);
            citizen.AddTownCitizenTimer(_random.GetGlobalRandom(0f, _config.IdleDuration.y));

            var view = Object.Instantiate(_config.Prefab, position, Quaternion.identity, parent);
            view.SetEntity(citizen);
        }

        private bool TryGetHousePosition(TownWalkMap map, out Vector2 position)
        {
            var start = _random.GetGlobalRandom(0, Mathf.Max(1, map.SpotCount));

            for (var i = 0; i < map.SpotCount; i++)
            {
                var spot = map.Spots[(start + i) % map.SpotCount];

                if (!spot.Valid || !spot.IsHouse)
                    continue;

                position = spot.Position;
                return true;
            }

            position = default;
            return false;
        }

        private void Despawn(TownWalkMap map, int count)
        {
            var citizens = _citizens.GetEntities(_citizensBuffer);

            for (var i = 0; i < count; i++)
            {
                var citizen = citizens[i];

                if (citizen.hasTownCitizenRepairSpot)
                    map.Spots[citizen.townCitizenRepairSpot.Value].Occupied = false;

                var view = citizen.townCitizenView.Value.GetComponent<TownEntityBehaviour>();
                view.ReleaseEntity();
                Object.Destroy(view.gameObject);
                citizen.Destroy();
            }
        }
    }
}
