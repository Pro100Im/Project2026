using UnityEngine;
using UnityEngine.UIElements;

namespace Code.Meta.Features.Game
{
    /// <summary>
    /// The dark clock sweep over a recharging slot: covers the whole element, then opens clockwise from twelve o'clock.
    /// The shape is the element's box with its border-radius (a square or a circle), the tint is its USS color.
    /// </summary>
    [UxmlElement]
    public sealed partial class CooldownSweepElement : VisualElement
    {
        private const int Segments = 64; // of the full turn
        private const float FullTurn = Mathf.PI * 2f;

        // Part of the cooldown still left: 1 is just used, 0 is ready.
        private float _left;

        public CooldownSweepElement()
        {
            pickingMode = PickingMode.Ignore;
            generateVisualContent += Draw;
        }

        public void SetLeft(float left)
        {
            left = Mathf.Clamp01(left);

            if (_left == left)
                return;

            _left = left;
            MarkDirtyRepaint();
        }

        private void Draw(MeshGenerationContext context)
        {
            var rect = contentRect;

            if (_left <= 0f || rect.width <= 1f || rect.height <= 1f)
                return;

            // The hand moves smoothly; the points after it stay on a fixed grid, so the outline does not wobble.
            var hand = (1f - _left) * Segments;
            var first = Mathf.FloorToInt(hand) + 1;
            var rim = Segments - first + 2;

            var half = rect.size * 0.5f;
            var radius = Mathf.Min(resolvedStyle.borderTopLeftRadius, Mathf.Min(half.x, half.y));
            Color32 tint = resolvedStyle.color;

            var mesh = context.Allocate(rim + 1, (rim - 1) * 3);
            mesh.SetNextVertex(MakeVertex(rect.center, tint));
            mesh.SetNextVertex(MakeVertex(rect.center + RimOffset(hand, half, radius), tint));

            for (var i = first; i <= Segments; i++)
                mesh.SetNextVertex(MakeVertex(rect.center + RimOffset(i, half, radius), tint));

            for (var i = 1; i < rim; i++)
            {
                mesh.SetNextIndex(0);
                mesh.SetNextIndex((ushort)i);
                mesh.SetNextIndex((ushort)(i + 1));
            }
        }

        // From the centre to the edge of a rounded box, clockwise from the top.
        private static Vector2 RimOffset(float segment, Vector2 half, float radius)
        {
            var angle = segment / Segments * FullTurn;
            var direction = new Vector2(Mathf.Sin(angle), -Mathf.Cos(angle));
            var abs = new Vector2(Mathf.Abs(direction.x), Mathf.Abs(direction.y));

            var distance = Mathf.Min(
                abs.x > 0.0001f ? half.x / abs.x : float.MaxValue,
                abs.y > 0.0001f ? half.y / abs.y : float.MaxValue);

            var corner = half - new Vector2(radius, radius);

            if (abs.x * distance > corner.x && abs.y * distance > corner.y)
            {
                var along = Vector2.Dot(abs, corner);
                var root = (along * along) - corner.sqrMagnitude + (radius * radius);
                distance = along + Mathf.Sqrt(Mathf.Max(0f, root));
            }

            return direction * distance;
        }

        private static Vertex MakeVertex(Vector2 position, Color32 tint) => new()
        {
            position = new Vector3(position.x, position.y, Vertex.nearZ),
            tint = tint,
        };
    }
}
