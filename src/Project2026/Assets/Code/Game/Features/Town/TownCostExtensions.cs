using Code.Game.StaticData.Configs;

namespace Code.Game.Features.Town
{
    public static class TownCostExtensions
    {
        public static bool CanAfford(this TownEntity exchequer, in TownCost cost) =>
            exchequer.townGold.Value >= cost.Gold
            && exchequer.townStone.Value >= cost.Stone
            && exchequer.townCrystal.Value >= cost.Crystal
            && exchequer.townWood.Value >= cost.Wood
            && exchequer.townKnowledge.Value >= cost.Knowledge;

        /// <summary>Takes the cost out of the exchequer and its view. The caller checks <see cref="CanAfford"/> and saves.</summary>
        public static void Spend(this TownEntity exchequer, in TownCost cost)
        {
            var view = exchequer.townExchequer.Value;

            if (cost.Gold > 0)
            {
                var value = exchequer.townGold.Value - cost.Gold;
                exchequer.ReplaceTownGold(value);

                if (view != null)
                    view.SetGold(value);
            }

            if (cost.Stone > 0)
            {
                var value = exchequer.townStone.Value - cost.Stone;
                exchequer.ReplaceTownStone(value);

                if (view != null)
                    view.SetStone(value);
            }

            if (cost.Crystal > 0)
            {
                var value = exchequer.townCrystal.Value - cost.Crystal;
                exchequer.ReplaceTownCrystal(value);

                if (view != null)
                    view.SetCrystal(value);
            }

            if (cost.Wood > 0)
            {
                var value = exchequer.townWood.Value - cost.Wood;
                exchequer.ReplaceTownWood(value);

                if (view != null)
                    view.SetWood(value);
            }

            if (cost.Knowledge > 0)
            {
                var value = exchequer.townKnowledge.Value - cost.Knowledge;
                exchequer.ReplaceTownKnowledge(value);

                if (view != null)
                    view.SetKnowledge(value);
            }
        }
    }
}
