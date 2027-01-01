using System.Collections.Generic;

namespace Code.Infrastructure.Persistence
{
    /// <summary>
    /// Before version 8 every level of a research was a node of its own (Gold1, Gold2...). They become levels of the first one.
    /// Before version 9 the knights ended with Elite, whose place the paladin took.
    /// </summary>
    public static class ResearchSaveMigration
    {
        // The nodes of a chain go in a row in ResearchId.
        private static readonly (ResearchId First, ResearchId Last)[] Chains =
        {
            (ResearchId.Block1, ResearchId.Block5),
            (ResearchId.Gold1, ResearchId.Gold5),
            (ResearchId.Fire1, ResearchId.Fire5),
            (ResearchId.Defense1, ResearchId.Defense5),
            (ResearchId.FireBurnDamage1, ResearchId.FireBurnDamage2),
            (ResearchId.FireBurnDuration1, ResearchId.FireBurnDuration2),
            (ResearchId.FireArea1, ResearchId.FireArea3),
            (ResearchId.IceArea1, ResearchId.IceArea3),
            (ResearchId.ManaFlow1, ResearchId.ManaFlow3),
            (ResearchId.BonusPig1, ResearchId.BonusPig5),
            (ResearchId.MicroStun1, ResearchId.MicroStun15)
        };

        /// <summary>True when the list was changed.</summary>
        public static bool MergeChains(List<ResearchProgressData> research)
        {
            var changed = false;

            for (var i = 0; i < Chains.Length; i++)
                changed |= Merge(research, Chains[i].First, Chains[i].Last);

            return changed;
        }

        /// <summary>Who owned the elite knight owns the paladin. True when the list was changed.</summary>
        public static bool ReplaceElite(List<ResearchProgressData> research)
        {
            var changed = false;
            var owned = false;

            for (var i = research.Count - 1; i >= 0; i--)
            {
                if (research[i].Id != ResearchId.EliteKnight)
                    continue;

                owned |= research[i].Level > 0;
                research.RemoveAt(i);
                changed = true;
            }

            if (owned)
                research.Add(new ResearchProgressData { Id = ResearchId.Paladin, Level = 1 });

            return changed;
        }

        private static bool Merge(List<ResearchProgressData> research, ResearchId first, ResearchId last)
        {
            var level = 0;
            var merged = false;

            for (var i = research.Count - 1; i >= 0; i--)
            {
                var node = research[i];

                if (node.Id <= first || node.Id > last)
                    continue;

                level += node.Level;
                research.RemoveAt(i);
                merged = true;
            }

            if (level == 0)
                return merged;

            for (var i = 0; i < research.Count; i++)
            {
                if (research[i].Id != first)
                    continue;

                research[i].Level += level;
                return true;
            }

            research.Add(new ResearchProgressData { Id = first, Level = level });
            return true;
        }
    }
}
