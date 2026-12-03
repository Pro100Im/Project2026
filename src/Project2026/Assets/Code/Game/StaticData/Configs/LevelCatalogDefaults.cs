using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    /// <summary>
    /// Stub level map: 52 nodes, left to right. A trunk splits into four lanes (A top .. D bottom),
    /// with dead-end spurs and crossovers (B into A, C into D); all four lanes converge on node 52.
    /// Every node points to the same level until real levels exist.
    /// </summary>
    public static class LevelCatalogDefaults
    {
        public const int NodeCount = 52;
        public static readonly Vector2 MapSize = new(4900f, 2400f);

        public static string IdOf(int number) => $"lvl_{number:00}";

        public static LevelNodeDefinition[] CreateNodes(LevelConfig level) => new[]
        {
            // Trunk and the fork into four lanes.
            Node(level, 1, 300, 1200),
            Node(level, 2, 600, 1150, 1),
            Node(level, 3, 900, 1250, 2),
            Node(level, 4, 1200, 1200, 3),
            Node(level, 5, 1480, 850, 4),
            Node(level, 6, 1480, 1560, 4),
            Node(level, 7, 1760, 480, 5),
            Node(level, 8, 1800, 1000, 5),
            Node(level, 9, 1800, 1450, 6),
            Node(level, 10, 1760, 1960, 6),

            // Lane A (top). 14 is a dead end; 17 also opens from lane B through 25.
            Node(level, 11, 2080, 420, 7),
            Node(level, 12, 2400, 350, 11),
            Node(level, 13, 2720, 430, 12),
            Node(level, 14, 2820, 180, 13),
            Node(level, 15, 3040, 380, 13),
            Node(level, 16, 3360, 330, 15),
            Node(level, 17, 3700, 440, 16, 25),
            Node(level, 18, 4100, 700, 17),

            // Lane B (upper middle). 22-23 and 50-51 are dead ends, 25 turns off into lane A.
            Node(level, 19, 2100, 950, 8),
            Node(level, 20, 2400, 1020, 19),
            Node(level, 21, 2700, 940, 20),
            Node(level, 22, 2850, 700, 21),
            Node(level, 23, 3100, 640, 22),
            Node(level, 24, 3000, 900, 21),
            Node(level, 25, 3330, 700, 24),

            // Lane C (lower middle). 32 and 49 are dead ends, 33-34 turn off into lane D.
            Node(level, 26, 2100, 1500, 9),
            Node(level, 27, 2400, 1440, 26),
            Node(level, 28, 2720, 1520, 27),
            Node(level, 29, 3040, 1480, 28),
            Node(level, 30, 3400, 1450, 29),
            Node(level, 31, 4000, 1450, 30),
            Node(level, 32, 2880, 1250, 28),
            Node(level, 33, 3150, 1730, 29),
            Node(level, 34, 3450, 1720, 33),

            // Lane D (bottom). 42-44 is a long dead end; 40 also opens from lane C through 34.
            Node(level, 35, 2080, 2020, 10),
            Node(level, 36, 2400, 1960, 35),
            Node(level, 37, 2720, 2040, 36),
            Node(level, 38, 3040, 1960, 37),
            Node(level, 39, 3360, 1960, 38),
            Node(level, 40, 3700, 1960, 39, 34),
            Node(level, 41, 4100, 1700, 40),
            Node(level, 42, 3000, 2230, 37),
            Node(level, 43, 3300, 2240, 42),
            Node(level, 44, 3600, 2210, 43),

            // Lane B, second half.
            Node(level, 45, 3330, 1010, 24),
            Node(level, 46, 3640, 940, 45),
            Node(level, 47, 3950, 1020, 46),
            Node(level, 48, 4250, 980, 47),
            Node(level, 49, 3700, 1650, 30),
            Node(level, 50, 3780, 1200, 46),
            Node(level, 51, 4050, 1180, 50),

            // Final: any of the four lane ends opens it.
            Node(level, 52, 4500, 1200, 18, 48, 31, 41),
        };

        // Placeholder until real levels exist: special badges at the fork, the dead ends, the lane ends and
        // the final; every third of the rest is a diamond.
        private static readonly int[] Special = { 4, 10, 14, 18, 23, 31, 41, 44, 48, 52 };

        private static LevelNodeShape ShapeOf(int number)
        {
            if (System.Array.IndexOf(Special, number) >= 0)
                return LevelNodeShape.Polygon;

            return number % 3 == 0 ? LevelNodeShape.Diamond : LevelNodeShape.Circle;
        }

        private static LevelNodeDefinition Node(LevelConfig level, int number, float x, float y, params int[] requires)
        {
            var ids = new string[requires.Length];

            for (var i = 0; i < requires.Length; i++)
                ids[i] = IdOf(requires[i]);

            return new LevelNodeDefinition(IdOf(number), number.ToString(), level, new Vector2(x, y), ShapeOf(number), false, ids);
        }
    }
}
