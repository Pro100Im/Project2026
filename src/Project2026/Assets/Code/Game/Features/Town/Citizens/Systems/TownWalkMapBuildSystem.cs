using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Town.Citizens.Systems
{
    /// <summary>
    /// Builds the walk map when the town opens and again when a building changes its level, because its sprite
    /// and its footprint change too. Citizens then drop what they were doing and choose again.
    /// </summary>
    public class TownWalkMapBuildSystem : IExecuteSystem
    {
        private const float SpotGap = 0.15f;
        private const float SpotSearchRadius = 0.45f;

        private readonly TownCitizensConfig _config;

        private readonly IGroup<TownEntity> _areas;
        private readonly IGroup<TownEntity> _buildings;
        private readonly IGroup<TownEntity> _citizens;

        private readonly List<TownEntity> _buildingsBuffer = new(16);
        private readonly List<TownEntity> _citizensBuffer = new(16);
        private readonly List<SpriteRenderer> _renderersBuffer = new(128);

        private int _builtFor;

        public TownWalkMapBuildSystem(TownCitizensConfig config)
        {
            _config = config;

            var town = Contexts.sharedInstance.town;
            _areas = town.GetGroup(TownMatcher.TownWalkArea);
            _buildings = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBuilding,
                    TownMatcher.TownBuildingType,
                    TownMatcher.TownBuildingLevel,
                    TownMatcher.TownView));
            _citizens = town.GetGroup(TownMatcher.TownCitizen);
        }

        public void Execute()
        {
            var entity = _areas.GetSingleEntity();

            if (entity == null)
                return;

            var buildings = _buildings.GetEntities(_buildingsBuffer);
            var levels = 17;

            for (var i = 0; i < buildings.Count; i++)
                levels = unchecked((levels * 31) + buildings[i].townBuildingLevel.Value);

            if (entity.hasTownWalkMap && _builtFor == levels)
                return;

            _builtFor = levels;

            var area = entity.townWalkArea.Value;

            if (!entity.hasTownWalkMap)
            {
                area.Ground.CompressBounds();
                entity.AddTownWalkMap(new TownWalkMap(area.Ground.GetComponent<Renderer>().bounds));
            }

            Build(entity.townWalkMap.Value, area, buildings);
            ResetCitizens();
        }

        private void Build(TownWalkMap map, TownWalkArea area, List<TownEntity> buildings)
        {
            var sortHeight = _config.Prefab.GetComponent<TownCitizenView>().SortHeight;

            map.Begin(area, _config.EdgeInset);

            for (var i = 0; i < area.ObstacleRoots.Length; i++)
            {
                area.ObstacleRoots[i].GetComponentsInChildren(_renderersBuffer);

                for (var r = 0; r < _renderersBuffer.Count; r++)
                {
                    if (TownObstacleShape.TryGet(_renderersBuffer[r], out var shape) && !shape.IsSmall)
                        Add(map, shape, sortHeight);
                }
            }

            _renderersBuffer.Clear();

            for (var i = 0; i < buildings.Count; i++)
            {
                var views = buildings[i].townView.Value.Renderers;

                for (var v = 0; v < views.Count; v++)
                {
                    if (TownObstacleShape.TryGet(views[v], out var shape))
                        Add(map, shape, sortHeight);
                }
            }

            map.End();

            for (var i = 0; i < buildings.Count; i++)
            {
                var isHouse = buildings[i].townBuildingType.Value == BuildingType.Houses;
                var views = buildings[i].townView.Value.Renderers;

                for (var v = 0; v < views.Count; v++)
                {
                    if (!TownObstacleShape.TryGet(views[v], out var shape))
                        continue;

                    AddSpot(map, shape, true, isHouse);
                    AddSpot(map, shape, false, isHouse);
                }
            }
        }

        private void Add(TownWalkMap map, TownObstacleShape shape, float sortHeight)
        {
            map.Block(shape.GetBlocked(_config.BodyRadius, sortHeight));
            map.Hide(shape.GetHidden(sortHeight * 2f, sortHeight)); // the renderer sits in the middle of the body
        }

        // Beside the wall when there is room, otherwise in front of the corner.
        private void AddSpot(TownWalkMap map, TownObstacleShape shape, bool leftSide, bool isHouse)
        {
            var wall = leftSide ? shape.Min.x : shape.Max.x;
            var outside = leftSide ? -1f : 1f;
            var beside = new Vector2(wall + (outside * (_config.BodyRadius + SpotGap)), shape.Min.y + SpotGap);
            var front = new Vector2(wall - (outside * SpotGap), shape.Min.y - (SpotGap * 2f));

            var valid =
                map.TryGetNearestOpen(beside, SpotSearchRadius, out var position) ||
                map.TryGetNearestOpen(front, SpotSearchRadius, out position);

            map.AddSpot(new TownRepairSpot
            {
                Position = position,
                Valid = valid,
                FaceLeft = position.x > (shape.Min.x + shape.Max.x) * 0.5f,
                IsHouse = isHouse
            });
        }

        private void ResetCitizens()
        {
            var citizens = _citizens.GetEntities(_citizensBuffer);

            for (var i = 0; i < citizens.Count; i++)
            {
                var citizen = citizens[i];

                // The occupied flags were cleared with the old spots.
                if (citizen.hasTownCitizenRepairSpot)
                    citizen.RemoveTownCitizenRepairSpot();

                citizen.townCitizenPath.Length = 0;
                citizen.ReplaceTownCitizenState(TownCitizenState.Idle);
                citizen.ReplaceTownCitizenTimer(0f);
            }
        }
    }
}
