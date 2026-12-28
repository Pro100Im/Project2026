using Code.Game.StaticData.Configs;
using Code.Game.StaticData.Data;
using Code.Game.StaticData.Property;
using System.Text;
using UnityEngine;

namespace Code.Meta.Features.LevelMap
{
    // What the scouts say about a level. Vague on purpose: no exact numbers, unknown enemies are never named.
    public static class LevelBriefingText
    {
        public const string Unknown = "???";

        private const int FewWaves = 3;
        private const int WaveRounding = 5;

        private const int FewEnemies = 5;
        private const int PackEnemies = 15;
        private const int CrowdEnemies = 40;

        // The most common enemy gets named when it makes at least this part of the level.
        private const float MostlyShare = 0.5f;

        // The last wave is this many times bigger than the first one.
        private const float SwellRatio = 1.5f;

        public static string Title(string nodeTitle) =>
            int.TryParse(nodeTitle, out _) ? $"LEVEL {nodeTitle}" : nodeTitle?.ToUpperInvariant();

        public static string Waves(int count)
        {
            if (count <= FewWaves)
                return "A FEW WAVES";

            var rounded = Mathf.Max(1, Mathf.RoundToInt((float)count / WaveRounding)) * WaveRounding;
            return $"ABOUT {rounded} WAVES";
        }

        public static string Amount(int count)
        {
            if (count <= FewEnemies)
                return "A FEW";

            if (count <= PackEnemies)
                return "PACK";

            return count <= CrowdEnemies ? "CROWD" : "HORDE";
        }

        // topName: null when the most common enemy is not discovered yet.
        public static string Description(WaveData[] waves, int total, int topCount, string topName, bool hasUnknown, bool hasMore)
        {
            if (total == 0)
                return "The scouts saw nobody.";

            var text = new StringBuilder(128);

            if (topCount < total * MostlyShare)
                text.Append("A mixed crowd.");
            else if (topName == null)
                text.Append("Mostly something unknown.");
            else
                text.Append("Mostly ").Append(Plural(topName.ToLowerInvariant())).Append('.');

            // "Mostly something unknown" has already said it.
            if (hasUnknown && (topName != null || topCount < total * MostlyShare))
                text.Append(" Something unknown walks among them.");

            if (hasMore)
                text.Append(" And others.");

            var hint = Hint(waves);

            if (hint != null)
                text.Append(' ').Append(hint);

            return text.ToString();
        }

        // One hint, the most useful first. Never says which enemy it is about.
        private static string Hint(WaveData[] waves)
        {
            var ranged = false;
            var blocking = false;

            for (var i = 0; i < waves.Length; i++)
            {
                var configs = waves[i].EntityConfigs;

                for (var j = 0; j < configs.Length; j++)
                {
                    if (configs[j] == null)
                        continue;

                    var attack = configs[j].GetProperty<AttackProperty>();
                    ranged |= attack != null && !attack.IsMelee;
                    blocking |= configs[j].GetProperty<PassiveBlockProperty>()?.Chance > 0f;
                }
            }

            if (ranged)
                return "Some strike from afar.";

            if (blocking)
                return "Some know how to block a blow.";

            var first = waves[0].EntityConfigs.Length;
            var last = waves[waves.Length - 1].EntityConfigs.Length;
            return last >= first * SwellRatio ? "The last waves are the worst." : null;
        }

        private static string Plural(string name)
        {
            if (name.EndsWith("fish"))
                return name;

            return name.EndsWith("thief") ? name.Substring(0, name.Length - 1) + "ves" : name + "s";
        }
    }
}
