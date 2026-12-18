namespace Code.Game.Features.Exchequer
{
    // Battle currency spending on the meta exchequer entity. Charged at once (not through a change request),
    // so two purchases in the same frame can't both pass the check against the old balance.
    public static class ExchequerSpendExtensions
    {
        public static bool CanAffordGold(this MetaEntity exchequer, int price) =>
            exchequer != null && exchequer.hasExchequerGoldCapacity && exchequer.exchequerGoldCapacity.Value >= price;

        public static bool CanAffordMeal(this MetaEntity exchequer, int price) =>
            exchequer != null && exchequer.hasExchequerMealCapacity && exchequer.exchequerMealCapacity.Value >= price;

        public static bool CanAffordMana(this MetaEntity exchequer, int price) =>
            exchequer != null && exchequer.hasExchequerManaCapacity && exchequer.exchequerManaCapacity.Value >= price;

        public static bool TrySpendGold(this MetaEntity exchequer, int price)
        {
            if (!exchequer.CanAffordGold(price))
                return false;

            if (price <= 0)
                return true;

            var value = exchequer.exchequerGoldCapacity.Value - price;
            exchequer.ReplaceExchequerGoldCapacity(value);

            if (exchequer.hasGameExchequer)
                exchequer.gameExchequer.Value.SetGold(value);

            return true;
        }

        public static bool TrySpendMeal(this MetaEntity exchequer, int price)
        {
            if (!exchequer.CanAffordMeal(price))
                return false;

            if (price <= 0)
                return true;

            var value = exchequer.exchequerMealCapacity.Value - price;
            exchequer.ReplaceExchequerMealCapacity(value);

            if (exchequer.hasGameExchequer)
                exchequer.gameExchequer.Value.SetMeal(value);

            return true;
        }

        public static bool TrySpendMana(this MetaEntity exchequer, int price)
        {
            if (!exchequer.CanAffordMana(price))
                return false;

            if (price <= 0)
                return true;

            var value = exchequer.exchequerManaCapacity.Value - price;
            exchequer.ReplaceExchequerManaCapacity(value);

            if (exchequer.hasGameExchequer)
                exchequer.gameExchequer.Value.SetMana(value);

            return true;
        }
    }
}
