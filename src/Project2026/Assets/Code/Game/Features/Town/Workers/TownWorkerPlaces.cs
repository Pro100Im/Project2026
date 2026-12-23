using Code.Game.Features.Town.Citizens;
using Code.Game.StaticData.Configs;
using System;
using UnityEngine;

namespace Code.Game.Features.Town.Workers
{
    [Serializable]
    public struct TownWorkerPlace
    {
        public Vector2 Offset; // of the feet from the center of the building, or from the target of the place
        public Vector2 Approach; // from the center of the building; zero means the common one of the config
        public bool FaceLeft;
    }

    /// <summary>Where the workers of a building stand to work and to hand over what they carry.</summary>
    public static class TownWorkerPlaces
    {
        private const float FrontGap = 0.1f;
        private const float RowGap = 0.2f;
        private const float SearchRadius = float.MaxValue; // a longer way is better than a stuck worker
        private const int DropsInRow = 3;
        private const float DropGap = 0.3f;

        /// <summary>Right at the building, or in its entrance. The walk map is closed there, see <see cref="TryGetApproach"/>.</summary>
        public static Vector2 GetWork(TownEntity building, TownEntity worker, out bool faceLeft)
        {
            var config = building.townBuildingConfig.Value.Worker;

            if (worker.isTownWorkerInside)
            {
                faceLeft = false;
                return (Vector2)GetOrigin(building) + config.Entrance;
            }

            return GetOutside(building, worker.townWorkerHome.Slot, out faceLeft);
        }

        public static Vector2 GetOutside(TownEntity building, int slot, out bool faceLeft)
        {
            var config = building.townBuildingConfig.Value.Worker;
            var places = config.WorkPlaces;

            Vector2 origin = TryGetTarget(building, slot, out var target)
                ? building.townWorkerTargets.Value[target].Origin
                : GetOrigin(building);

            if (places.Length == 0)
            {
                faceLeft = false;
                return origin + config.Entrance;
            }

            var place = places[slot % places.Length];
            faceLeft = place.FaceLeft;

            return origin + place.Offset + (Vector2.down * (slot / places.Length * RowGap));
        }

        /// <summary>What the worker of the slot strikes outside, when it is not the building itself.</summary>
        public static bool TryGetTarget(TownEntity building, int slot, out int index)
        {
            var places = building.townBuildingConfig.Value.Worker.WorkPlaces.Length;
            index = places > 0 ? slot % places : 0;

            return building.hasTownWorkerTargets &&
                index < building.townWorkerTargets.Value.Length &&
                building.townWorkerTargets.Value[index].View;
        }

        /// <summary>
        /// The open cell from which the worker steps up to the work place: in front of it, or where the config says
        /// when the front is closed by decor. The cell nearest to the place itself may be behind the building.
        /// </summary>
        public static bool TryGetApproach(
            TownWalkMap map, TownEntity building, TownEntity worker, Vector2 work, out Vector2 position)
        {
            position = default;

            // A target stands apart from the building. Counted from the target, so the workers on both sides of it
            // come the same way and none goes around the building.
            if (!worker.isTownWorkerInside && TryGetTarget(building, worker.townWorkerHome.Slot, out var target))
                return map.TryGetNearestOpen(
                    building.townWorkerTargets.Value[target].Origin, SearchRadius, out position);

            var config = building.townBuildingConfig.Value.Worker;
            var configured = config.Approach;

            // Each worker outside comes from the side of the own place, so nobody runs across the front.
            if (!worker.isTownWorkerInside && config.WorkPlaces.Length > 0)
            {
                var place = config.WorkPlaces[worker.townWorkerHome.Slot % config.WorkPlaces.Length];

                if (place.Approach != Vector2.zero)
                    configured = place.Approach;
            }

            if (configured != Vector2.zero)
                return map.TryGetNearestWalkable((Vector2)GetOrigin(building) + configured, out position);

            var renderers = building.townView.Value.Renderers;

            return renderers.Count > 0 &&
                TownObstacleShape.TryGet(renderers[0], out var shape) &&
                map.TryGetNearestOpen(new Vector2(work.x, shape.Min.y - FrontGap), SearchRadius, out position);
        }

        public static bool TryGetDrop(
            TownWalkMap map, TownWalkArea area, TownWorkerConfig config, int slot, out Vector2 position)
        {
            position = default;

            if (!TownObstacleShape.TryGet(area.Castle, out var shape))
                return false;

            var front = new Vector2(
                ((shape.Min.x + shape.Max.x) * 0.5f) + (((slot % DropsInRow) - 1) * DropGap),
                shape.Min.y - FrontGap) + config.DropOffset;

            return map.TryGetNearestOpen(front, SearchRadius, out position);
        }

        // Not the shaken position.
        private static Vector3 GetOrigin(TownEntity building) => building.hasTownBuildingShake
            ? building.townBuildingShake.Origin
            : building.townView.Value.transform.position;
    }
}
