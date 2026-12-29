using Code.Game.Features.Level;

namespace Code.Game.Features.Barrier
{
    /// <summary>Barriers on the navigation grid: which steps go through one and whether a unit has one on its way.</summary>
    public static class BarrierNav
    {
        // How far ahead a unit looks for a barrier on its way, cells; more than the detection range of a melee enemy.
        private const int LookAhead = 12;

        /// <summary>Is there a barrier under the footprint that starts at the cell? The footprint has to fit the grid (see LevelArena.Fit).</summary>
        public static bool HasBarrier(LevelArena arena, int cell, int clearance)
        {
            for (var y = 0; y < clearance; y++)
            {
                for (var x = 0; x < clearance; x++)
                {
                    if (arena.Barrier[cell + x + (y * arena.Width)] != 0)
                        return true;
                }
            }

            return false;
        }

        /// <summary>A diagonal step that squeezes past the corner of a barrier; a diagonal line of them has no gaps.</summary>
        public static bool CutsBarrier(LevelArena arena, int x, int y, int dir, int clearance)
        {
            if ((dir & 1) == 0)
                return false;

            return HasBarrier(arena, x + LevelArena.DirX[dir] + (y * arena.Width), clearance)
                || HasBarrier(arena, x + ((y + LevelArena.DirY[dir]) * arena.Width), clearance);
        }

        /// <summary>
        /// Does the way of the enemy in this sim slot lead through a barrier close ahead? With a gap or a short way
        /// around the field leads there instead, and the enemy has no reason to break the barrier.
        /// </summary>
        public static bool IsOnTheWay(LevelArena arena, int slot)
        {
            var position = arena.UnitPos[slot];

            for (var clearance = arena.UnitClearance[slot]; clearance >= 1; clearance--)
            {
                var shift = (clearance - 1) * arena.CellSize * 0.5f;
                var cell = arena.IndexAt(position.x - shift, position.y - shift);
                var offset = LevelArena.FieldSlot(NavField.EnemyGoal, clearance) * arena.CellCount;

                if (cell < 0 || arena.Integration[offset + cell] == LevelArena.Unreachable)
                    continue;

                return Trace(arena, offset, cell, clearance);
            }

            return true;
        }

        private static bool Trace(LevelArena arena, int offset, int cell, int clearance)
        {
            for (var step = 0; step < LookAhead; step++)
            {
                var dir = arena.FlowDir[offset + cell];

                if (dir == LevelArena.NoDirection)
                    return false;

                if (CutsBarrier(arena, cell % arena.Width, cell / arena.Width, dir, clearance))
                    return true;

                cell += LevelArena.DirX[dir] + (LevelArena.DirY[dir] * arena.Width);

                if (HasBarrier(arena, cell, clearance))
                    return true;
            }

            return false;
        }
    }
}
