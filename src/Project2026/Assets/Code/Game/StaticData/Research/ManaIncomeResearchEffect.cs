using System;

namespace Code.Game.StaticData.Research
{
    /// <summary>Owned node: <see cref="Value"/> more mana every ResearchCatalog.ManaIncomeInterval of a running wave.</summary>
    [Serializable]
    public class ManaIncomeResearchEffect : ResearchEffect
    {
        public int Value;

        public override void ApplyTown(TownEntity node) => node.AddResearchManaBonus(Value);

        public override void ApplyGame(GameEntity node) => node.AddResearchManaBonus(Value);
    }
}
