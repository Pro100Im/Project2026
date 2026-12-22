using System;
using UnityEngine;
using UnityEngine.Tilemaps;

namespace Code.Game.Features.Town.Citizens
{
    /// <summary>
    /// Scene references the walk map of the town is built from. Town buildings are not listed here,
    /// they come from their entities.
    /// </summary>
    public class TownWalkArea : MonoBehaviour
    {
        [field: SerializeField] public Tilemap Ground { get; private set; }

        // Ground tiles nobody can stand on (the cliff under the island).
        [field: SerializeField] public TileBase[] BlockedTiles { get; private set; } = Array.Empty<TileBase>();

        // Every SpriteRenderer under these roots is an obstacle.
        [field: SerializeField] public Transform[] ObstacleRoots { get; private set; } = Array.Empty<Transform>();

        // Workers bring what they carry to its front.
        [field: SerializeField] public SpriteRenderer Castle { get; private set; }

        public bool IsGround(Vector2 position)
        {
            var tile = Ground.GetTile(Ground.WorldToCell(position));

            return tile != null && Array.IndexOf(BlockedTiles, tile) < 0;
        }

#if UNITY_EDITOR
        private void OnDrawGizmosSelected()
        {
            if (!Application.isPlaying)
                return;

            var entity = Contexts.sharedInstance.town.GetGroup(TownMatcher.TownWalkMap).GetSingleEntity();

            if (entity == null)
                return;

            var map = entity.townWalkMap.Value;

            Gizmos.color = new Color(0f, 1f, 0f, 0.35f);
            for (var i = 0; i < map.WalkableCount; i++)
                Gizmos.DrawCube(map.GetWalkablePosition(i), Vector3.one * (TownWalkMap.CellSize * 0.8f));

            Gizmos.color = Color.red;
            for (var i = 0; i < map.SpotCount; i++)
            {
                if (map.Spots[i].Valid)
                    Gizmos.DrawWireSphere(map.Spots[i].Position, 0.1f);
            }
        }
#endif
    }
}
