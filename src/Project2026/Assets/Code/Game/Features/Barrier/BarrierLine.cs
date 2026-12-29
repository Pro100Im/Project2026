using Code.Game.Features.Level;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Barrier
{
    /// <summary>Cells an ice wall takes; shared by the cast and the aiming marker, so the ghosts are always the crystals that grow.</summary>
    public static class BarrierLine
    {
        public const int MaxLength = 9;

        private const int FlowSampleCells = 2;

        /// <summary>
        /// A line across the way of the enemies through the cell under the point (world units). It grows from there to
        /// both sides; a side that meets a wall stops and the other one takes the rest. Empty when the cell under the
        /// point is not free. Clears <paramref name="cells"/> first.
        /// </summary>
        public static void Collect(LevelArena arena, Vector2 point, int length, List<int> cells)
        {
            cells.Clear();

            var center = arena.IndexAt(point.x, point.y);

            if (!IsFree(arena, center))
                return;

            cells.Add(center);

            var x = center % arena.Width;
            var y = center / arena.Width;
            var dir = GetLineDirection(arena, x, y);
            var dx = LevelArena.DirX[dir];
            var dy = LevelArena.DirY[dir];
            var forward = true;
            var backward = true;

            length = Mathf.Min(length, MaxLength);

            for (var step = 1; cells.Count < length && (forward || backward); step++)
            {
                forward = forward && TryAdd(arena, x + (dx * step), y + (dy * step), cells);

                if (cells.Count < length)
                    backward = backward && TryAdd(arena, x - (dx * step), y - (dy * step), cells);
            }
        }

        public static bool CanPlace(LevelArena arena, Vector2 point) => IsFree(arena, arena.IndexAt(point.x, point.y));

        private static bool TryAdd(LevelArena arena, int x, int y, List<int> cells)
        {
            if (x < 0 || y < 0 || x >= arena.Width || y >= arena.Height)
                return false;

            var index = x + (y * arena.Width);

            if (!IsFree(arena, index))
                return false;

            cells.Add(index);
            return true;
        }

        private static bool IsFree(LevelArena arena, int index) =>
            index >= 0 && arena.Tile[index] != 0 && arena.Blocked[index] == 0 && arena.Barrier[index] == 0;

        /// <summary>Across the average flow around the cell: one cell alone would make the line jump between directions.</summary>
        private static int GetLineDirection(LevelArena arena, int x, int y)
        {
            var offset = LevelArena.FieldSlot(NavField.EnemyGoal, 1) * arena.CellCount;
            var flow = Vector2.zero;

            for (var cy = Mathf.Max(0, y - FlowSampleCells); cy <= Mathf.Min(arena.Height - 1, y + FlowSampleCells); cy++)
            {
                for (var cx = Mathf.Max(0, x - FlowSampleCells); cx <= Mathf.Min(arena.Width - 1, x + FlowSampleCells); cx++)
                {
                    var direction = arena.FlowDir[offset + cx + (cy * arena.Width)];

                    if (direction != LevelArena.NoDirection)
                        flow += LevelArena.DirVector[direction];
                }
            }

            if (flow.sqrMagnitude < 0.01f)
                return 2; // no flow here: a vertical line

            var octant = Mathf.RoundToInt(Mathf.Atan2(flow.y, flow.x) / (Mathf.PI * 0.25f));

            return (octant + 8 + 2) % 8;
        }
    }
}
