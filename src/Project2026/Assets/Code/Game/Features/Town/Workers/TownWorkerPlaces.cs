using Code.Game.Features.Town.Citizens;
using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.Features.Town.Workers
{
    [Serializable]
    public struct TownWorkerPlace
    {
        public Vector2 Offset; // of the feet from the center of the building
        public bool FaceLeft;
    }

    /// <summary>Where the workers of a building stand to work and to hand over what they carry.</summary>
    public static class TownWorkerPlaces
    {
        private const float FrontGap = 0.1f;
        private const float RowGap = 0.2f;
        private const float SearchRadius = 1f;
        private const int DropsInRow = 3;
        private const float DropGap = 0.3f;

        /// <summary>Right at the building, or in its entrance. The walk map is closed there, see <see cref="TryGetApproach"/>.</summary>
        public static Vector2 GetWork(TownEntity building, TownEntity worker, out bool faceLeft)
        {
            var config = building.townBuildingConfig.Value.Worker;
            Vector2 origin = GetOrigin(building);

            if (worker.isTownWorkerInside)
            {
                faceLeft = false;
                return origin + config.Entrance;
            }

            return GetOutside(config, origin, worker.townWorkerHome.Slot, out faceLeft);
        }

        public static Vector2 GetOutside(TownEntity building, int slot, out bool faceLeft) =>
            GetOutside(building.townBuildingConfig.Value.Worker, GetOrigin(building), slot, out faceLeft);

        /// <summary>
        /// The open cell in front of the building from which the worker steps up to the work place. The cell nearest
        /// to the place itself may be behind the building.
        /// </summary>
        public static bool TryGetApproach(TownWalkMap map, TownEntity building, Vector2 work, out Vector2 position)
        {
            position = default;

            var renderers = building.townView.Value.Renderers;

            return renderers.Count > 0 &&
                TownObstacleShape.TryGet(renderers[0], out var shape) &&
                map.TryGetNearestOpen(new Vector2(work.x, shape.Min.y - FrontGap), SearchRadius, out position);
        }

        public static bool TryGetDrop(TownWalkMap map, TownWalkArea area, int slot, out Vector2 position)
        {
            position = default;

            if (!TownObstacleShape.TryGet(area.Castle, out var shape))
                return false;

            var front = new Vector2(
                ((shape.Min.x + shape.Max.x) * 0.5f) + (((slot % DropsInRow) - 1) * DropGap),
                shape.Min.y - FrontGap);

            return map.TryGetNearestOpen(front, SearchRadius, out position);
        }

        private static Vector2 GetOutside(TownWorkerConfig config, Vector2 origin, int slot, out bool faceLeft)
        {
            var places = config.WorkPlaces;

            if (places.Length == 0)
            {
                faceLeft = false;
                return origin + config.Entrance;
            }

            var place = places[slot % places.Length];
            faceLeft = place.FaceLeft;

            return origin + place.Offset + (Vector2.down * (slot / places.Length * RowGap));
        }

        // Not the shaken position.
        private static Vector3 GetOrigin(TownEntity building) => building.hasTownBuildingShake
            ? building.townBuildingShake.Origin
            : building.townView.Value.transform.position;
    }
}
