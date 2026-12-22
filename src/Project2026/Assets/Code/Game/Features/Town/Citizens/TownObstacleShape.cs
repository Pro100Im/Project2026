using UnityEngine;

namespace Code.Game.Features.Town.Citizens
{
    /// <summary>
    /// The visible part of a sprite in the world and the area around its base where feet must not stand.
    /// </summary>
    public readonly struct TownObstacleShape
    {
        private const float MinSize = 0.4f;       // smaller decor (mushrooms, grass) is walked over
        private const float MinDepth = 0.2f;
        private const float SortMargin = 0.03f;
        private const float VisibleHead = 0.25f;  // this much of a citizen above the top is enough to see them
        private const float TreeHeight = 1f;
        private const float TreePivotHeight = 0.3f;
        private const float TrunkWidth = 0.3f;

        public readonly Vector2 Min;
        public readonly Vector2 Max;

        private readonly float _sortY;

        private TownObstacleShape(Vector2 min, Vector2 max, float sortY)
        {
            Min = min;
            Max = max;
            _sortY = sortY;
        }

        public bool IsSmall => Max.x - Min.x < MinSize;

        public static bool TryGet(SpriteRenderer renderer, out TownObstacleShape shape)
        {
            shape = default;

            if (!renderer || !renderer.sprite)
                return false;

            // Sprite bounds include the transparent padding of the texture, the mesh does not.
            var vertices = renderer.sprite.vertices;
            var min = new Vector2(float.MaxValue, float.MaxValue);
            var max = new Vector2(float.MinValue, float.MinValue);

            for (var i = 0; i < vertices.Length; i++)
            {
                var vertex = vertices[i];

                if (renderer.flipX)
                    vertex.x = -vertex.x;

                Vector2 point = renderer.transform.TransformPoint(vertex);
                min = Vector2.Min(min, point);
                max = Vector2.Max(max, point);
            }

            var sortY = renderer.spriteSortPoint == SpriteSortPoint.Center
                ? renderer.bounds.center.y
                : renderer.transform.position.y;

            shape = new TownObstacleShape(min, max, sortY);
            return true;
        }

        /// <summary>Where a citizen is drawn behind the sprite and mostly covered by it.</summary>
        public Rect GetHidden(float bodyHeight, float citizenSortHeight) => Rect.MinMaxRect(
            Min.x,
            _sortY - citizenSortHeight,
            Max.x,
            Mathf.Max(_sortY - citizenSortHeight, Max.y - bodyHeight + VisibleHead));

        /// <summary>
        /// Between the base and the line where a citizen starts to be drawn behind the sprite, the drawing order
        /// would be wrong, so that whole band is blocked.
        /// </summary>
        public Rect GetBlocked(float bodyRadius, float citizenSortHeight)
        {
            var behindLine = _sortY - citizenSortHeight;
            var bottom = Mathf.Min(Min.y, behindLine) - SortMargin;
            var top = Mathf.Max(Min.y + MinDepth, behindLine) + SortMargin;

            var left = Min.x;
            var right = Max.x;

            // Only the trunk of a tree stands on the ground.
            if (Max.y - Min.y > TreeHeight && _sortY - Min.y < TreePivotHeight)
            {
                var center = (left + right) * 0.5f;
                left = center - (TrunkWidth * 0.5f);
                right = center + (TrunkWidth * 0.5f);
            }

            return Rect.MinMaxRect(left - bodyRadius, bottom, right + bodyRadius, top);
        }
    }
}
