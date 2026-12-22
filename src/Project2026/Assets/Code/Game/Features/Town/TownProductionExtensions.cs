using UnityEngine;

namespace Code.Game.Features.Town
{
    public static class TownProductionExtensions
    {
        /// <summary>Gives the building its product with the research bonus; the fraction is kept for the next time.</summary>
        public static void AddProduction(this TownEntity building, int amount)
        {
            var multiplier = building.hasTownProductionMultiplier ? building.townProductionMultiplier.Value : 1f;
            var scaled = amount * multiplier;

            if (building.hasTownProductionRemainder)
                scaled += building.townProductionRemainder.Value;

            var whole = Mathf.FloorToInt(scaled);
            building.ReplaceTownProductionRemainder(scaled - whole);

            if (whole <= 0)
                return;

            var gained = building.hasTownResourceGained ? building.townResourceGained.Value : 0;
            building.ReplaceTownResourceGained(gained + whole);
        }
    }
}
